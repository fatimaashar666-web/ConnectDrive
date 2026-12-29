from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PushSendResult:
    provider_message_id: str


class PushDeliveryError(Exception):
    def __init__(
        self,
        message: str,
        *,
        retryable: bool = False,
        error_code: str | None = None,
        invalid_token: bool = False,
    ):
        super().__init__(message)
        self.retryable = retryable
        self.error_code = error_code
        self.invalid_token = invalid_token


class PushProvider(Protocol):
    async def send_push(
        self,
        token: str,
        title: str,
        body: str,
        data: dict[str, str] | None = None,
        subscription_info: dict | None = None,
    ) -> PushSendResult:
        ...
