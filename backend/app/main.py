import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.rate_limit import limiter
from app.services.campaign_worker_service import campaign_worker_loop

from app.routers.segment import router as segment_router
from app.routers.template import router as template_router
from app.routers.campaign import router as campaign_router
from app.routers.campaign_run import router as campaign_run_router
from app.routers.app import router as app_router
from app.routers.auth import router as auth_router
from app.routers.organization import router as organization_router
from app.routers.organization_member import router as organization_member_router
from app.routers.user import router as user_router
from app.routers.contact import router as contact_router
from app.routers.contact_identity import (
    router as contact_identity_router,
    verification_router as contact_identity_verification_router,
)
from app.routers.tag import router as tag_router,contact_tag_router
from app.routers.subscription import (
    app_subscription_router,
    router as subscription_router,
)
from app.routers.event import router as event_router
from app.routers.event_definition import router as event_definition_router
from app.routers.api_key import router as api_key_router
from app.routers.webhooks import router as webhooks_router
from app.routers.web_push import router as web_push_router
from app.routers.sdk import router as sdk_router

logger = logging.getLogger(__name__)


def rate_limit_exceeded_handler(
    request: Request,
    exc: Exception,
) -> Response:
    if not isinstance(exc, RateLimitExceeded):
        raise exc
    return _rate_limit_exceeded_handler(request, exc)

@asynccontextmanager
async def lifespan(app: FastAPI):
    worker_task = None

    if settings.CAMPAIGN_WORKER_ENABLED:
        worker_task = asyncio.create_task(
            campaign_worker_loop(),
            name="connectdrive-campaign-worker",
        )
        logger.info("Campaign worker enabled.")

    try:
        yield
    finally:
        if worker_task is not None:
            worker_task.cancel()

            with suppress(asyncio.CancelledError):
                await worker_task

            logger.info("Campaign worker shut down.")

app = FastAPI(
    title="ConnectDrive API",
    description="Multi-tenant customer engagement platform",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in (settings.CORS_ORIGINS or settings.FRONTEND_URL).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-CSRF-Token",
        "X-Auth-Transport",
        "X-API-Key",
        "X-Requested-With",
    ],
    max_age=600,
)


app.include_router(auth_router, prefix="/api/v1")
app.include_router(user_router, prefix="/api/v1")
app.include_router(app_router, prefix="/api/v1")
app.include_router(organization_router, prefix="/api/v1")
app.include_router(organization_member_router, prefix="/api/v1")
app.include_router(segment_router, prefix="/api/v1")
app.include_router(template_router, prefix="/api/v1")
app.include_router(campaign_router, prefix="/api/v1")
app.include_router(campaign_run_router, prefix="/api/v1")
app.include_router(contact_router, prefix="/api/v1")
app.include_router(contact_identity_router, prefix="/api/v1")
app.include_router(contact_identity_verification_router, prefix="/api/v1")
app.include_router(tag_router, prefix="/api/v1")
app.include_router(contact_tag_router, prefix="/api/v1")
app.include_router(subscription_router, prefix="/api/v1")
app.include_router(app_subscription_router, prefix="/api/v1")
app.include_router(event_router, prefix="/api/v1")
app.include_router(event_definition_router, prefix="/api/v1")
app.include_router(api_key_router, prefix="/api/v1")
app.include_router(webhooks_router, prefix="/api/v1")
app.include_router(web_push_router, prefix="/api/v1")
app.include_router(sdk_router, prefix="/api/v1")

@app.get("/")
async def root():
    return {
        "message": "Welcome to ConnectDrive API",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
