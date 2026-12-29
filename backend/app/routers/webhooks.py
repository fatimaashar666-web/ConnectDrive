
import json
import base64
import hashlib
import hmac
from urllib.parse import parse_qs

from sqlalchemy import select

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.dependencies import get_db
from app.services.resend_webhook_service import (
    WebhookSignatureError,
    process_resend_event,
    verify_resend_signature,
)
from app.models.contact_identity import ContactIdentity
from app.models.subscription import Subscription
from app.schemas.subscription import SubscriptionUpdate
from app.services.contact_identity_service import normalize_identifier
from app.services.subscription_service import update_subscription
from app.services.veevotech_webhook_service import process_veevotech_delivery_report

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/veevotech/sms-delivery")
async def receive_veevotech_sms_delivery_report(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    secret = settings.VEEVO_SMS_WEBHOOK_SECRET
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Veevo SMS delivery webhook is not configured.",
        )

    supplied_secret = request.headers.get("X-Veevo-Webhook-Secret", "")
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        supplied_secret = authorization.removeprefix("Bearer ").strip()
    if not supplied_secret or not hmac.compare_digest(supplied_secret, secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Veevo webhook credentials.",
        )

    raw_body = await request.body()
    try:
        parsed = json.loads(raw_body) if raw_body else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        try:
            parsed = {
                key: values[-1]
                for key, values in parse_qs(raw_body.decode("utf-8")).items()
            }
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Veevo webhook payload encoding.",
            ) from exc

    if not isinstance(parsed, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Veevo webhook payload must be a JSON object or form data.",
        )

    try:
        result = await process_veevotech_delivery_report(db, parsed)
        await db.commit()
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception:
        await db.rollback()
        raise

    if result == "retry":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Veevo delivery report could not be matched yet. Please retry.",
        )
    return {"received": True, "result": result}


@router.post("/resend")
async def receive_resend_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if not settings.RESEND_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Resend webhook secret is not configured.",
        )

    raw_body = await request.body()

    try:
        verify_resend_signature(
            payload=raw_body,
            webhook_id=request.headers.get("svix-id"),
            timestamp=request.headers.get("svix-timestamp"),
            signature=request.headers.get("svix-signature"),
            secret=settings.RESEND_WEBHOOK_SECRET,
        )
    except WebhookSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload.",
        ) from exc

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook payload must be a JSON object.",
        )

    webhook_id = request.headers.get("svix-id")
    if not webhook_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing webhook ID.",
        )

    try:
        result = await process_resend_event(
            db=db,
            webhook_id=webhook_id,
            payload=payload,
        )
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    if result == "retry":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook could not be processed yet. Please retry.",
        )

    return {
        "received": True,
        "result": result,
    }


@router.post("/twilio/sms")
async def receive_twilio_sms_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Record SMS opt-outs from Twilio's signed inbound message webhook."""
    if not settings.TWILIO_AUTH_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Twilio webhook verification is not configured.",
        )

    form = await request.form()
    params = {str(key): str(value) for key, value in form.multi_items()}
    supplied_signature = request.headers.get("X-Twilio-Signature", "")
    signed_url = f"{settings.BACKEND_URL.rstrip('/')}/api/v1/webhooks/twilio/sms"
    signature_payload = signed_url + "".join(
        f"{key}{params[key]}" for key in sorted(params)
    )
    expected_signature = base64.b64encode(
        hmac.new(
            settings.TWILIO_AUTH_TOKEN.encode(),
            signature_payload.encode(),
            hashlib.sha1,
        ).digest()
    ).decode()
    if not supplied_signature or not hmac.compare_digest(
        supplied_signature, expected_signature
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Twilio webhook signature.",
        )

    message = params.get("Body", "").strip().upper()
    from_number = params.get("From", "").strip()
    if message in {"STOP", "STOPALL", "UNSUBSCRIBE", "CANCEL", "END", "QUIT"} and from_number:
        normalized_number = normalize_identifier("phone", from_number)
        subscriptions = await db.scalars(
            select(Subscription)
            .join(
                ContactIdentity,
                (ContactIdentity.organization_id == Subscription.organization_id)
                & (ContactIdentity.app_id == Subscription.app_id)
                & (ContactIdentity.contact_id == Subscription.contact_id),
            )
            .where(
                Subscription.channel == "sms",
                Subscription.status == "subscribed",
                ContactIdentity.channel == "phone",
                ContactIdentity.normalized_identifier == normalized_number,
                ContactIdentity.is_primary.is_(True),
            )
        )
        for subscription in subscriptions.all():
            await update_subscription(
                db,
                subscription,
                SubscriptionUpdate(
                    status="unsubscribed",
                    consent_source="sms_keyword_stop",
                    subscription_metadata={
                        **subscription.subscription_metadata,
                        "opt_out_keyword": message,
                    },
                ),
            )

    return Response(
        content="<?xml version=\"1.0\" encoding=\"UTF-8\"?><Response></Response>",
        media_type="application/xml",
    )
