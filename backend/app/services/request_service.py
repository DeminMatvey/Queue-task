import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.request import Request, RequestStatus

# Допустимые переходы статусов
ALLOWED_TRANSITIONS: dict[RequestStatus, set[RequestStatus]] = {
    RequestStatus.queued: {RequestStatus.processing},
    RequestStatus.processing: {RequestStatus.done, RequestStatus.failed},
    RequestStatus.done: set(),
    RequestStatus.failed: set(),
}


class InvalidTransitionError(Exception):
    def __init__(self, current: RequestStatus, target: RequestStatus) -> None:
        self.current = current
        self.target = target
        super().__init__(f"Invalid transition {current.value} -> {target.value}")


async def create_request(session: AsyncSession, text: str) -> Request:
    request = Request(status=RequestStatus.queued, text=text)
    session.add(request)
    await session.commit()
    await session.refresh(request)
    return request


async def get_request(session: AsyncSession, request_id: uuid.UUID) -> Request | None:
    return await session.get(Request, request_id)


async def list_requests(
    session: AsyncSession,
    status: RequestStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Request], int]:
    base = select(Request)
    count_q = select(func.count()).select_from(Request)

    if status is not None:
        base = base.where(Request.status == status)
        count_q = count_q.where(Request.status == status)

    base = base.order_by(Request.created_at.desc()).limit(limit).offset(offset)

    items = (await session.execute(base)).scalars().all()
    total = (await session.execute(count_q)).scalar_one()
    return list(items), total


async def transition(
    session: AsyncSession, request: Request, target: RequestStatus
) -> Request:
    if target not in ALLOWED_TRANSITIONS[request.status]:
        raise InvalidTransitionError(request.status, target)
    request.status = target
    await session.commit()
    await session.refresh(request)
    return request


async def claim_for_processing(
    session: AsyncSession, request_id: uuid.UUID
) -> Request | None:
    """
    Атомарно переводит queued -> processing.
    Возвращает Request, если захват удался, иначе None (уже обработан/не существует).
    """
    stmt = (
        update(Request)
        .where(Request.id == request_id, Request.status == RequestStatus.queued)
        .values(status=RequestStatus.processing)
        .returning(Request.id)
    )
    result = await session.execute(stmt)
    claimed = result.scalar_one_or_none()
    await session.commit()
    if claimed is None:
        return None
    return await session.get(Request, request_id)


async def finish(
    session: AsyncSession,
    request_id: uuid.UUID,
    *,
    category: str | None = None,
) -> Request | None:
    stmt = (
        update(Request)
        .where(Request.id == request_id, Request.status == RequestStatus.processing)
        .values(status=RequestStatus.done, category=category, error_reason=None)
        .returning(Request.id)
    )
    result = await session.execute(stmt)
    ok = result.scalar_one_or_none()
    await session.commit()
    if ok is None:
        return None
    return await session.get(Request, request_id)


async def fail(
    session: AsyncSession, request_id: uuid.UUID, reason: str
) -> Request | None:
    stmt = (
        update(Request)
        .where(Request.id == request_id, Request.status == RequestStatus.processing)
        .values(status=RequestStatus.failed, error_reason=reason[:2000])
        .returning(Request.id)
    )
    result = await session.execute(stmt)
    ok = result.scalar_one_or_none()
    await session.commit()
    if ok is None:
        return None
    return await session.get(Request, request_id)