"""Run with: python -m app.workers.campaign_worker"""

import asyncio
import logging

from app.db.session import AsyncSessionLocal, engine
from app.services.campaign_worker_service import run_worker_cycle

logger = logging.getLogger(__name__)
POLL_INTERVAL_SECONDS = 5


async def run_forever() -> None:
    logger.info("Campaign worker started")
    try:
        while True:
            try:
                async with AsyncSessionLocal() as db:
                    result = await run_worker_cycle(db)
                if (
                    result["scheduled_campaigns"]
                    or result["published_outbox_events"]
                    or result["failed_outbox_events"]
                    or result["processed_runs"]
                ):
                    logger.info("Campaign worker cycle: %s", result)
            except Exception:
                logger.exception("Campaign worker cycle failed")
            await asyncio.sleep(POLL_INTERVAL_SECONDS)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_forever())
