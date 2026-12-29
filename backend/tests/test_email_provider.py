
import httpx
import pytest

from unittest.mock import AsyncMock, patch

from app.services.email_provider import (
    EmailDeliveryError,
    ResendEmailProvider,
)


@pytest.fixture
def provider():
    return ResendEmailProvider(
        api_key="test_api_key",
        from_email="test@example.com",
    )


@pytest.mark.asyncio
async def test_resend_provider_success(provider):
    mock_response = httpx.Response(
        200,
        json={"id": "resend-message-123"},
        request=httpx.Request("POST", "https://api.resend.com/emails"),
    )

    with patch(
        "app.services.email_provider.httpx.AsyncClient"
    ) as client_class:
        client = AsyncMock()
        client.post.return_value = mock_response

        client_class.return_value.__aenter__.return_value = client

        result = await provider.send_email(
            recipient="recipient@example.com",
            subject="Welcome",
            body="Hello!",
        )

    assert result.provider_message_id == "resend-message-123"

    client.post.assert_awaited_once()


@pytest.mark.asyncio
async def test_resend_provider_rate_limit_is_retryable(provider):
    mock_response = httpx.Response(
        429,
        json={"message": "Rate limit exceeded"},
        request=httpx.Request("POST", "https://api.resend.com/emails"),
    )

    with patch(
        "app.services.email_provider.httpx.AsyncClient"
    ) as client_class:
        client = AsyncMock()
        client.post.return_value = mock_response

        client_class.return_value.__aenter__.return_value = client

        with pytest.raises(EmailDeliveryError) as exc:
            await provider.send_email(
                "recipient@example.com",
                "Welcome",
                "Hello!",
            )

    assert exc.value.retryable is True
    assert exc.value.error_code == "RESEND_HTTP_429"


@pytest.mark.asyncio
async def test_resend_provider_server_error_is_retryable(provider):
    mock_response = httpx.Response(
        500,
        json={"message": "Internal server error"},
        request=httpx.Request("POST", "https://api.resend.com/emails"),
    )

    with patch(
        "app.services.email_provider.httpx.AsyncClient"
    ) as client_class:
        client = AsyncMock()
        client.post.return_value = mock_response

        client_class.return_value.__aenter__.return_value = client

        with pytest.raises(EmailDeliveryError) as exc:
            await provider.send_email(
                "recipient@example.com",
                "Welcome",
                "Hello!",
            )

    assert exc.value.retryable is True
    assert exc.value.error_code == "RESEND_HTTP_500"


@pytest.mark.asyncio
async def test_resend_provider_bad_request_is_not_retryable(provider):
    mock_response = httpx.Response(
        400,
        json={"message": "Invalid recipient"},
        request=httpx.Request("POST", "https://api.resend.com/emails"),
    )

    with patch(
        "app.services.email_provider.httpx.AsyncClient"
    ) as client_class:
        client = AsyncMock()
        client.post.return_value = mock_response

        client_class.return_value.__aenter__.return_value = client

        with pytest.raises(EmailDeliveryError) as exc:
            await provider.send_email(
                "invalid",
                "Welcome",
                "Hello!",
            )

    assert exc.value.retryable is False
    assert exc.value.error_code == "RESEND_HTTP_400"


@pytest.mark.asyncio
async def test_resend_provider_timeout_is_retryable(provider):
    with patch(
        "app.services.email_provider.httpx.AsyncClient"
    ) as client_class:
        client = AsyncMock()
        client.post.side_effect = httpx.TimeoutException(
            "Request timed out"
        )

        client_class.return_value.__aenter__.return_value = client

        with pytest.raises(EmailDeliveryError) as exc:
            await provider.send_email(
                "recipient@example.com",
                "Welcome",
                "Hello!",
            )

    assert exc.value.retryable is True
    assert exc.value.error_code == "RESEND_TIMEOUT"
