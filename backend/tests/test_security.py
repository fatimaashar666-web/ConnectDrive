import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    create_refresh_token,
    hash_refresh_token,
)


def test_access_token_creation_and_decoding():
    from uuid import uuid4

    user_id = uuid4()

    token = create_access_token(
        user_id,
        email_verified=True,
        token_version=0,
    )

    decoded_user_id, token_version = decode_access_token(token)

    assert decoded_user_id == user_id
    assert token_version == 0
    
def test_tampered_access_token_rejected():
    from uuid import uuid4

    token = create_access_token(uuid4(), email_verified=True, token_version=0)

    tampered_token = token[:-1] + (
        "A" if token[-1] != "A" else "B"
    )

    with pytest.raises(ValueError):
        decode_access_token(tampered_token)


def test_refresh_tokens_are_random():
    first_token = create_refresh_token()
    second_token = create_refresh_token()

    assert first_token != second_token


def test_refresh_token_hash_is_deterministic():
    token = "test-refresh-token"

    first_hash = hash_refresh_token(token)
    second_hash = hash_refresh_token(token)

    assert first_hash == second_hash
    assert first_hash != token

