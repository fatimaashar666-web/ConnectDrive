from dataclasses import dataclass
from typing import Protocol
from uuid import uuid4

import httpx


@dataclass(frozen=True)
class SmsSendResult:
    provider_message_id: str


class SmsDeliveryError(Exception):
    def __init__(self, message: str, *, retryable: bool = False, error_code: str | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.error_code = error_code


class SmsProvider(Protocol):
    async def send_sms(self, recipient: str, body: str, idempotency_key: str | None = None) -> SmsSendResult:
        ...


class DevelopmentSmsProvider:
    async def send_sms(self, recipient: str, body: str, idempotency_key: str | None = None) -> SmsSendResult:
        message_id = f"dev-sms-{uuid4()}"
        print("=== DEVELOPMENT SMS (NOT SENT) ===")
        print(f"To: {recipient}\nBody: {body}\nSimulated message ID: {message_id}")
        print("==================================")
        return SmsSendResult(provider_message_id=message_id)


class VeevoSmsProvider:
    """Sends SMS through Veevo Tech's documented JSON REST API."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        sender: str | None = None,
        timeout: float = 15.0,
    ):
        if not base_url.strip() or not api_key.strip():
            raise ValueError("Veevo SMS base URL and API key are required.")
        if not base_url.startswith("https://"):
            raise ValueError("Veevo SMS base URL must use HTTPS.")
        self.url = f"{base_url.rstrip('/')}/sendsms"
        self.api_key = api_key
        self.sender = sender.strip() if sender and sender.strip() else None
        self.timeout = timeout

    async def send_sms(
        self,
        recipient: str,
        body: str,
        idempotency_key: str | None = None,
    ) -> SmsSendResult:
        payload: dict[str, str] = {
            "apikey": self.api_key,
            "receivernum": recipient,
            "textmessage": body,
        }
        if self.sender:
            payload["sendernum"] = self.sender

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(self.url, json=payload)
        except httpx.TimeoutException as exc:
            raise SmsDeliveryError(
                "Veevo request timed out; delivery outcome may be unknown.",
                error_code="VEEVO_TIMEOUT",
            ) from exc
        except httpx.RequestError as exc:
            raise SmsDeliveryError(
                "Veevo network error; delivery outcome may be unknown.",
                error_code="VEEVO_NETWORK_ERROR",
            ) from exc

        if response.status_code >= 400:
            detail = response.text[:500]
            raise SmsDeliveryError(
                detail or "Veevo rejected the SMS request.",
                retryable=response.status_code == 429,
                error_code=f"VEEVO_HTTP_{response.status_code}",
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise SmsDeliveryError(
                "Invalid response from Veevo.",
                error_code="VEEVO_INVALID_RESPONSE",
            ) from exc

        if not isinstance(data, dict):
            raise SmsDeliveryError(
                "Invalid response from Veevo.",
                error_code="VEEVO_INVALID_RESPONSE",
            )

        if str(data.get("STATUS", "")).upper() != "SUCCESSFUL":
            error_code = str(data.get("ERROR_CODE") or "VEEVO_REJECTED")
            description = str(
                data.get("ERROR_DESCRIPTION")
                or data.get("ERROR_FILTER")
                or "Veevo rejected the SMS request."
            )
            raise SmsDeliveryError(
                description[:500],
                error_code=f"VEEVO_{error_code}"[:100],
            )

        message_id = data.get("MESSAGE_ID")
        if not isinstance(message_id, (str, int)) or not str(message_id):
            raise SmsDeliveryError(
                "Veevo response did not include a message ID.",
                error_code="VEEVO_MISSING_MESSAGE_ID",
            )
        return SmsSendResult(provider_message_id=str(message_id))
