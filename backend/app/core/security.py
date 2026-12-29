import base64
import hashlib
import json
import time
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID
import uuid
import jwt
from pwdlib import PasswordHash

from app.core.config import settings


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)

def create_access_token(user_id: UUID, email_verified: bool, token_version: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "token_version": token_version,
        "email_verified": email_verified,
        "exp": expire,
        "type": "access"
    }

    return jwt.encode(
            payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
   


def decode_access_token(token: str) ->  tuple[uuid.UUID, int]:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require":["exp","sub"]}
        )

         # Ensure this is an access token, not another token type.
        if payload.get("type") != "access":
            raise ValueError("Invalid token type")
        
        user_id = payload.get("sub")
        token_version = payload.get("token_version")
        
        if user_id is None:
            raise ValueError("Token does not contain user ID")
        
        if token_version is None: 
            raise ValueError( "Token does not contain token version" )

        if not isinstance(token_version, int):
            raise ValueError("Invalid email verification claim")
                
        return uuid.UUID(user_id),int(token_version)
        
    except (
        jwt.PyJWTError,
        ValueError,
        TypeError,
        AttributeError,
        ) as exc:
        raise ValueError("Invalid or expired access token") from exc
    
def hash_access_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

def create_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

def create_api_key(key_type: str) -> str:
    """
    Generate a cryptographically secure API key.
    The raw key must only be returned once.
    """
    if key_type not in {"public", "secret"}:
        raise ValueError("Invalid API key type.")

    prefix = "cd_pub_" if key_type == "public" else "cd_sec_"

    return prefix + secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    """
    Return a SHA-256 hash of an API key.
    Only this hash is stored in the database.
    """
    return hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()