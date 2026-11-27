import uuid

from arq.connections import ArqRedis
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_arq_pool, get_session
from app.models.request import RequestStatus
from app.schemas.request import RequestCreate, RequestList, RequestOut
from app.services import request_service

router = APIRouter(prefix="/api/requests", tags=["requests"])


@router.post("", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
async def create_request(
    payload: RequestCreate,
    session: AsyncSession = Depends(get_session),
    arq: ArqRedis = Depends(get_arq_pool),
) -> RequestOut:
    request = await request_service.create_request(session, payload.text)
    # Компромисс: enqueue после коммита. Если enqueue упадёт — запись останется queued.
    await arq.enqueue_job("process_request", str(request.id))
    return RequestOut.model_validate(request)


@router.get("", response_model=RequestList)
async def list_requests(
    status_filter: RequestStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> RequestList:
    items, total = await request_service.list_requests(
        session, status_filter, limit, offset
    )
    return RequestList(
        items=[RequestOut.model_validate(i) for i in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{request_id}", response_model=RequestOut)
async def get_request(
    request_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> RequestOut:
    request = await request_service.get_request(session, request_id)
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return RequestOut.model_validate(request)


@router.patch("/{request_id}/status", response_model=RequestOut)
async def update_status(
    request_id: uuid.UUID,
    target: RequestStatus,
    session: AsyncSession = Depends(get_session),
) -> RequestOut:
    request = await request_service.get_request(session, request_id)
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    try:
        updated = await request_service.transition(session, request, target)
    except request_service.InvalidTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invalid transition {exc.current.value} -> {exc.target.value}",
        ) from exc
    return RequestOut.model_validate(updated)