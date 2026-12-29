from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services.push_provider import PushDeliveryError
from app.services.web_push_provider import (
    PublicOnlyResolver,
    WebPushProvider,
    validate_push_endpoint,
)
from app.core.config import settings
from app.schemas.contact_identity import ContactIdentityCreate
from pydantic import ValidationError


@pytest.mark.asyncio
async def test_web_push_provider_sends_serialized_payload_with_vapid():
    sender = AsyncMock(return_value=SimpleNamespace(headers={"location": "https://push.example.test/id"}))
    provider = WebPushProvider(
        "private-key",
        "mailto:push@example.test",
        sender=sender,
    )

    result = await provider.send_push(
        token="unused-token-compatibility-field",
        title="Hello",
        body="World",
        data={"campaign": "welcome"},
        subscription_info={
            "endpoint": "https://push.example.test/subscription/123",
            "keys": {"p256dh": "public-key", "auth": "auth-secret"},
        },
    )

    assert result.provider_message_id == "https://push.example.test/id"
    assert sender.await_args is not None
    kwargs = sender.await_args.kwargs
    assert kwargs["subscription_info"]["keys"]["auth"] == "auth-secret"
    assert '"title":"Hello"' in kwargs["data"]
    assert kwargs["vapid_private_key"] == "private-key"
    assert kwargs["vapid_claims"] == {"sub": "mailto:push@example.test"}


@pytest.mark.asyncio
async def test_web_push_rejects_private_literal_endpoint_before_sending():
    sender = AsyncMock()
    provider = WebPushProvider(
        "private-key", "mailto:push@example.test", sender=sender
    )

    with pytest.raises(PushDeliveryError) as error:
        await provider.send_push(
            token="",
            title="Hello",
            body="World",
            subscription_info={
                "endpoint": "https://127.0.0.1/private",
                "keys": {"p256dh": "public-key", "auth": "auth-secret"},
            },
        )

    assert error.value.error_code == "invalid_endpoint"
    sender.assert_not_awaited()


@pytest.mark.asyncio
async def test_web_push_retries_provider_server_errors():
    sender = AsyncMock(
        side_effect=RuntimeError(
            "provider response",
        )
    )
    sender.side_effect.response = SimpleNamespace(status=503)
    provider = WebPushProvider(
        "private-key", "mailto:push@example.test", sender=sender
    )

    with pytest.raises(PushDeliveryError) as error:
        await provider.send_push(
            token="",
            title="Hello",
            body="World",
            subscription_info={
                "endpoint": "https://push.example.test/subscription/123",
                "keys": {"p256dh": "public-key", "auth": "auth-secret"},
            },
        )

    assert error.value.retryable is True
    assert error.value.error_code == "provider_rejected"


@pytest.mark.asyncio
async def test_web_push_marks_gone_subscriptions_invalid():
    sender = AsyncMock(side_effect=RuntimeError("subscription expired"))
    sender.side_effect.response = SimpleNamespace(status=410)
    provider = WebPushProvider(
        "private-key", "mailto:push@example.test", sender=sender
    )

    with pytest.raises(PushDeliveryError) as error:
        await provider.send_push(
            token="",
            title="Hello",
            body="World",
            subscription_info={
                "endpoint": "https://push.example.test/subscription/expired",
                "keys": {"p256dh": "public-key", "auth": "auth-secret"},
            },
        )

    assert error.value.invalid_token is True
    assert error.value.retryable is False
    assert error.value.error_code == "subscription_gone"


@pytest.mark.asyncio
async def test_web_push_rejects_missing_subscription_keys_without_sending():
    sender = AsyncMock()
    provider = WebPushProvider(
        "private-key", "mailto:push@example.test", sender=sender
    )

    with pytest.raises(PushDeliveryError) as error:
        await provider.send_push(
            token="",
            title="Hello",
            body="World",
            subscription_info={
                "endpoint": "https://push.example.test/subscription/123",
                "keys": {"p256dh": "public-key"},
            },
        )

    assert error.value.error_code == "invalid_subscription"
    sender.assert_not_awaited()


@pytest.mark.asyncio
async def test_web_push_rejects_payload_over_provider_limit():
    sender = AsyncMock()
    provider = WebPushProvider(
        "private-key", "mailto:push@example.test", sender=sender
    )

    with pytest.raises(PushDeliveryError) as error:
        await provider.send_push(
            token="",
            title="Hello",
            body="x" * 5000,
            subscription_info={
                "endpoint": "https://push.example.test/subscription/123",
                "keys": {"p256dh": "public-key", "auth": "auth-secret"},
            },
        )

    assert error.value.error_code == "payload_too_large"
    sender.assert_not_awaited()


@pytest.mark.asyncio
async def test_dns_resolver_rejects_non_public_addresses():
    class StubResolver:
        async def resolve(self, host, port, family):
            return [{"host": "10.0.0.5"}]

        async def close(self):
            return None

    resolver = PublicOnlyResolver(StubResolver())

    with pytest.raises(OSError, match="non-public"):
        await resolver.resolve("push.attacker.test", 443)


def test_web_push_endpoint_requires_https():
    with pytest.raises(PushDeliveryError) as error:
        validate_push_endpoint("http://push.example.test/subscription")

    assert error.value.error_code == "invalid_endpoint"


def test_web_push_identity_requires_browser_keys():
    with pytest.raises(ValidationError):
        ContactIdentityCreate(
            channel="web_push",
            identifier="https://push.example.test/subscription/123",
        )

    payload = ContactIdentityCreate(
        channel="web_push",
        identifier="https://push.example.test/subscription/123",
        identity_metadata={
            "keys": {"p256dh": "public-key", "auth": "auth-key"}
        },
    )
    assert payload.identity_metadata["keys"]["auth"] == "auth-key"


@pytest.mark.asyncio
async def test_vapid_public_key_endpoint(client, monkeypatch):
    monkeypatch.setattr(
        settings,
        "WEB_PUSH_VAPID_PUBLIC_KEY",
        "browser-public-key",
    )
    response = await client.get("/api/v1/push/vapid-public-key")

    assert response.status_code == 200
    assert response.json() == {"public_key": "browser-public-key"}
