import asyncio
import logging
import random
import uuid

from arq.worker import Retry

from app.config import get_settings
from app.db.session import SessionLocal
from app.services import request_service
from app.services.llm import categorize

logger = logging.getLogger(__name__)
settings = get_settings()


async def process_request(ctx, request_id: str) -> None:
    rid = uuid.UUID(request_id)
    job_try = ctx.get("job_try", 1)

    async with SessionLocal() as session:
        claimed = await request_service.claim_for_processing(session, rid)
        if claimed is None:
            logger.info("skip request %s: not claimable (idempotent skip)", rid)
            return

        try:
            delay = random.uniform(settings.worker_min_seconds, settings.worker_max_seconds)
            logger.info("processing request %s, sleep=%.2fs try=%d", rid, delay, job_try)
            await asyncio.sleep(delay)

            if random.random() < settings.worker_fail_rate:
                raise RuntimeError("simulated worker failure")

            category = await categorize(claimed.text)
            await request_service.finish(session, rid, category=category)
            logger.info("request %s done, category=%s", rid, category)
        except Exception as exc:
            logger.exception("request %s failed on try=%d: %s", rid, job_try, exc)
            if job_try < settings.worker_max_tries:
                # откатываем в queued, чтобы ретрай мог снова захватить
                await _reset_to_queued(session, rid)
                raise Retry(defer=2 ** job_try) from exc
            await request_service.fail(session, rid, str(exc))


async def _reset_to_queued(session, rid: uuid.UUID) -> None:
    from sqlalchemy import update

    from app.models.request import Request, RequestStatus

    await session.execute(
        update(Request)
        .where(Request.id == rid, Request.status == RequestStatus.processing)
        .values(status=RequestStatus.queued)
    )
    await session.commit()