
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    #Database
    DATABASE_URL: str

    #application security
    SECRET_KEY: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    #Email Provider
    RESEND_API_KEY: str
    RESEND_WEBHOOK_SECRET: str | None = None
    EMAIL_FROM: str
    EMAIL_PROVIDER: str = "development"

    # SMS provider
    SMS_PROVIDER: str = "development"
    VEEVO_SMS_BASE_URL: str | None = None
    VEEVO_SMS_API_KEY: str | None = None
    VEEVO_SMS_SENDER: str | None = None
    VEEVO_SMS_WEBHOOK_SECRET: str | None = None
    
    #Application URLs
    FRONTEND_URL: str = "https://enthusiastic-smile-production-c5ffdceb.up.railway.app"
    CORS_ORIGINS: str = "https://enthusiastic-smile-production-c5ffdceb.up.railway.app"
    BACKEND_URL: str = "https://connectdrive-production.up.railway.app"
    ENVIRONMENT = "production"
    # Google OAuth (credentials are kept in backend/.env)
    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None
    GOOGLE_REDIRECT_URI: str | None = None

    # Campaign Worker
    CAMPAIGN_WORKER_ENABLED: bool = False

    # Authentication cookies
    ACCESS_COOKIE_NAME: str = "access_token"
    REFRESH_COOKIE_NAME: str = "refresh_token"
    CSRF_COOKIE_NAME: str = "csrf_token"

    COOKIE_SECURE: bool = True
    COOKIE_SAMESITE: str = "lax"
    COOKIE_DOMAIN: str | None = None

    @field_validator("COOKIE_DOMAIN", mode="before")
    @classmethod
    def normalize_cookie_domain(cls, value: object) -> object:
        # Railway variables are often set to the literal text "none" to mean
        # unset. Browsers interpret Domain=none as an invalid cookie domain.
        if isinstance(value, str) and value.strip().lower() in {"", "none", "null"}:
            return None
        return value
    
    #Identity Verification
    ALLOW_TEST_IDENTITY_VERIFICATION: bool = False

    #Push Provider
    PUSH_PROVIDER: str = "webpush"

    # environment
    ENVIRONMENT: str = "production"

    #Web Push / VAPID
    WEB_PUSH_VAPID_PUBLIC_KEY: str | None = None
    WEB_PUSH_VAPID_PRIVATE_KEY: str | None = None
    WEB_PUSH_VAPID_SUBJECT: str | None = None
    
    #Web Push Subscription Encryption
    WEB_PUSH_ENCRYPTION_KEY: str | None = None
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()  # pyright: ignore[reportCallIssue]
