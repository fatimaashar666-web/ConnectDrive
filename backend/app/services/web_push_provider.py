import asyncio
import ipaddress
import json
import logging
import socket
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

from app.services.push_provider import (
    PushDeliveryError,
    PushProvider,
    PushSendResult,
)


logger = logging.getLogger(__name__)
MAX_PUSH_PAYLOAD_BYTES = 4096
SEND_TIMEOUT_SECONDS = 10


def validate_push_endpoint(endpoint: str) -> None:
    parsed = urlsplit(endpoint)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or parsed.port not in (None, 443)
    ):
        raise PushDeliveryError(
            "Web Push endpoint must be a valid HTTPS URL on port 443.",
            error_code="invalid_endpoint",
        )

    try:
        address = ipaddress.ip_address(parsed.hostname)
    except ValueError:
        return

    if not address.is_global:
        raise PushDeliveryError(
            "Web Push endpoint cannot target a non-public address.",
            error_code="invalid_endpoint",
        )


class PublicOnlyResolver:
    """Reject DNS answers that could route Web Push requests to private hosts."""

    def __init__(self, resolver: Any):
        self._resolver = resolver

    async def resolve(
        self,
        host: str,
        port: int = 0,
        family: int = socket.AF_INET,
    ) -> list[dict[str, Any]]:
        resolved = await self._resolver.resolve(host, port, family)
        for item in resolved:
            try:
                address = ipaddress.ip_address(item["host"])
            except ValueError as exc:
                raise OSError("Push endpoint resolved to an invalid address.") from exc
            if not address.is_global:
                raise OSError("Push endpoint resolved to a non-public address.")
        return resolved

    async def close(self) -> None:
        await self._resolver.close()


class WebPushProvider(PushProvider):
    """RFC 8030 Web Push provider using VAPID and encrypted payloads."""

    def __init__(
        self,
        vapid_private_key: str,
        vapid_subject: str,
        *,
        sender: Callable[..., Any] | None = None,
    ):
        if not vapid_private_key.strip():
            raise ValueError("WEB_PUSH_VAPID_PRIVATE_KEY is not configured.")
        if not vapid_subject.startswith(("mailto:", "https://")):
            raise ValueError(
                "WEB_PUSH_VAPID_SUBJECT must be a mailto: or HTTPS URI."
            )
        self.vapid_private_key = vapid_private_key
        self.vapid_subject = vapid_subject
        self._sender = sender

    async def send_push(
        self,
        token: str,
        title: str,
        body: str,
        data: dict[str, str] | None = None,
        subscription_info: dict | None = None,
    ) -> PushSendResult:
        if not subscription_info:
            raise PushDeliveryError(
                "Web Push subscription keys are required.",
                error_code="missing_subscription",
            )

        endpoint = subscription_info.get("endpoint")
        keys = subscription_info.get("keys")
        if not isinstance(endpoint, str) or not isinstance(keys, dict):
            raise PushDeliveryError(
                "Web Push subscription is invalid.",
                error_code="invalid_subscription",
            )
        validate_push_endpoint(endpoint)

        if not isinstance(keys.get("p256dh"), str) or not isinstance(
            keys.get("auth"), str
        ):
            raise PushDeliveryError(
                "Web Push subscription must include p256dh and auth keys.",
                error_code="invalid_subscription",
            )

        payload = json.dumps(
            {"title": title, "body": body, "data": data or {}},
            separators=(",", ":"),
        )
        if len(payload.encode("utf-8")) > MAX_PUSH_PAYLOAD_BYTES:
            raise PushDeliveryError(
                "Web Push payload exceeds the supported size.",
                error_code="payload_too_large",
            )

        try:
            response = await self._send(
                subscription_info={"endpoint": endpoint, "keys": keys},
                payload=payload,
            )
        except PushDeliveryError:
            raise
        except Exception as exc:
            status_code = self._status_code(exc)
            if status_code in (404, 410):
                raise PushDeliveryError(
                    "Web Push subscription is no longer valid.",
                    error_code="subscription_gone",
                    invalid_token=True,
                ) from exc
            retryable = status_code in (408, 425, 429) or (
                status_code is not None and status_code >= 500
            ) or self._is_transport_error(exc)
            error_code = (
                "provider_rejected"
                if status_code is not None
                else "provider_unavailable"
            )
            logger.warning(
                "Web Push request failed (status=%s, retryable=%s).",
                status_code,
                retryable,
            )
            raise PushDeliveryError(
                "Web Push service rejected or could not accept the notification.",
                retryable=retryable,
                error_code=error_code,
            ) from exc

        response_headers = getattr(response, "headers", {}) or {}
        provider_id = response_headers.get("location") or f"webpush-{uuid4()}"
        return PushSendResult(provider_message_id=str(provider_id))

    async def _send(self, *, subscription_info: dict, payload: str) -> Any:
        if self._sender is not None:
            result = self._sender(
                subscription_info=subscription_info,
                data=payload,
                vapid_private_key=self.vapid_private_key,
                vapid_claims={"sub": self.vapid_subject},
                timeout=SEND_TIMEOUT_SECONDS,
            )
            if asyncio.iscoroutine(result):
                return await result
            return result

        try:
            import aiohttp
            from pywebpush import webpush_async
        except ImportError as exc:
            raise PushDeliveryError(
                "Install the pywebpush dependency to enable Web Push.",
                error_code="provider_not_installed",
            ) from exc

        resolver = PublicOnlyResolver(aiohttp.resolver.DefaultResolver())
        connector = aiohttp.TCPConnector(resolver=resolver)
        timeout = aiohttp.ClientTimeout(total=SEND_TIMEOUT_SECONDS)
        async with aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            trust_env=False,
        ) as session:
            return await webpush_async(
                subscription_info=subscription_info,
                data=payload,
                vapid_private_key=self.vapid_private_key,
                vapid_claims={"sub": self.vapid_subject},
                ttl=60,
                timeout=SEND_TIMEOUT_SECONDS,
                aiohttp_session=session,
            )

    @staticmethod
    def _status_code(exc: Exception) -> int | None:
        response = getattr(exc, "response", None)
        return getattr(response, "status", None) or getattr(
            response, "status_code", None
        )

    @staticmethod
    def _is_transport_error(exc: Exception) -> bool:
        try:
            import aiohttp
        except ImportError:
            return isinstance(exc, (TimeoutError, OSError))
        return isinstance(
            exc,
            (TimeoutError, OSError, aiohttp.ClientError),
        )
