import hashlib
import hmac
import json

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _fernet() -> Fernet:
    key = settings.WEB_PUSH_ENCRYPTION_KEY
    if not key:
        raise ValueError("WEB_PUSH_ENCRYPTION_KEY is not configured.")
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise ValueError("WEB_PUSH_ENCRYPTION_KEY is invalid.") from exc


def encrypt_web_push_subscription(
    endpoint: str,
    keys: dict[str, str],
) -> tuple[str, dict[str, str]]:
    """Encrypt endpoint and browser keys, returning an opaque keyed lookup ID."""
    fernet = _fernet()
    key_bytes = settings.WEB_PUSH_ENCRYPTION_KEY.encode("ascii")
    endpoint_hash = hmac.new(
        key_bytes,
        endpoint.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    payload = json.dumps(
        {"endpoint": endpoint, "keys": keys},
        separators=(",", ":"),
    ).encode("utf-8")
    ciphertext = fernet.encrypt(payload).decode("ascii")
    return endpoint_hash, {"web_push_ciphertext": ciphertext}


def decrypt_web_push_subscription(identity_metadata: dict) -> dict:
    ciphertext = identity_metadata.get("web_push_ciphertext")
    if not isinstance(ciphertext, str):
        raise ValueError("Encrypted Web Push subscription data is missing.")
    try:
        payload = _fernet().decrypt(ciphertext.encode("ascii"))
        subscription = json.loads(payload)
    except (InvalidToken, UnicodeEncodeError, json.JSONDecodeError) as exc:
        raise ValueError("Web Push subscription data cannot be decrypted.") from exc
    if not isinstance(subscription, dict):
        raise ValueError("Decrypted Web Push subscription data is invalid.")
    return subscription
