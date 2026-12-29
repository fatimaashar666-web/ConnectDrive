from dataclasses import dataclass
from typing import Protocol
from uuid import uuid4

import httpx


RESEND_API_URL = "https://api.resend.com/emails"


@dataclass(frozen=True)
class EmailSendResult:
    provider_message_id: str


class EmailDeliveryError(Exception):
    def __init__(
        self,
        message: str,
        *,
        retryable: bool = False,
        error_code: str | None = None,
    ):
        super().__init__(message)
        self.retryable = retryable
        self.error_code = error_code


class EmailProvider(Protocol):
    async def send_email(
        self,
        recipient: str,
        subject: str,
        body: str,
        idempotency_key: str | None = None,
    ) -> EmailSendResult:
        ...


class DevelopmentEmailProvider:
    """Simulates email delivery during development."""

    async def send_email(
        self,
        recipient: str,
        subject: str,
        body: str,
        idempotency_key: str | None = None,
    ) -> EmailSendResult:
        message_id = f"dev-{uuid4()}"

        print("=== DEVELOPMENT EMAIL ===")
        print(f"To: {recipient}")
        print(f"Subject: {subject}")
        print(f"Body: {body}")
        print(f"Simulated message ID: {message_id}")
        print("========================")

        return EmailSendResult(provider_message_id=message_id)


class ResendEmailProvider:
    """Sends real emails through Resend."""

    def __init__(
        self,
        api_key: str,
        from_email: str,
        timeout: float = 15.0,
    ):
        if not api_key.strip():
            raise ValueError("Resend API key cannot be empty.")

        if not from_email.strip():
            raise ValueError("Sender email cannot be empty.")

        self.api_key = api_key
        self.from_email = from_email
        self.timeout = timeout

    async def send_email(
        self,
        recipient: str,
        subject: str,
        body: str,
        idempotency_key: str | None = None,
    ) -> EmailSendResult:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        payload = {
            "from": self.from_email,
            "to": [recipient],
            "subject": subject,
            "text": body,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:
                response = await client.post(
                    RESEND_API_URL,
                    headers=headers,
                    json=payload,
                )

        except httpx.TimeoutException as exc:
            raise EmailDeliveryError(
                "Resend request timed out.",
                retryable=True,
                error_code="RESEND_TIMEOUT",
            ) from exc

        except httpx.RequestError as exc:
            raise EmailDeliveryError(
                "Resend network error.",
                retryable=True,
                error_code="RESEND_NETWORK_ERROR",
            ) from exc

        if response.status_code >= 400:
            retryable = (
                response.status_code in (408, 429)
                or response.status_code >= 500
            )

            try:
                error_data = response.json()
                message = error_data.get(
                    "message",
                    "Resend rejected the request.",
                )
            except (ValueError, AttributeError):
                message = "Resend rejected the request."

            raise EmailDeliveryError(
                str(message)[:500],
                retryable=retryable,
                error_code=f"RESEND_HTTP_{response.status_code}",
            )

        try:
            response_data = response.json()
            message_id = response_data.get("id")
        except (ValueError, AttributeError) as exc:
            raise EmailDeliveryError(
                "Invalid response from Resend.",
                error_code="RESEND_INVALID_RESPONSE",
            ) from exc

        if not isinstance(message_id, str) or not message_id:
            raise EmailDeliveryError(
                "Resend response did not contain a message ID.",
                error_code="RESEND_MISSING_MESSAGE_ID",
            )

        return EmailSendResult(
            provider_message_id=message_id
        )
