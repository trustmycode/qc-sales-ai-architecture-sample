from __future__ import annotations

import asyncio
import logging

from sqlalchemy.exc import SQLAlchemyError

from app.main import default_container
from app.observability.logging import configure_logging
from app.worker.delivery import process_one_delivery
from app.worker.processor import process_one_job
from app.worker.reaper import recover_stale_work

logger = logging.getLogger(__name__)


async def run_worker() -> None:
    configure_logging()
    container = default_container()
    ticks = 0
    while True:
        try:
            processed_job = await process_one_job(container)
            processed_delivery = await process_one_delivery(container)
            ticks += 1
            if ticks % 30 == 0:
                await recover_stale_work(container)
            if not processed_job and not processed_delivery:
                await asyncio.sleep(container.settings.worker_poll_seconds)
        except (SQLAlchemyError, RuntimeError) as error:
            logger.error(
                "worker.iteration_failed",
                extra={"error_type": type(error).__name__},
            )
            await asyncio.sleep(container.settings.worker_poll_seconds)


if __name__ == "__main__":
    asyncio.run(run_worker())
