import uuid

import pytest
from arq.worker import Retry

from app.models.request import Request, RequestStatus
from app.worker import tasks


class _SessionCtx:
    """Синхронный контекстный менеджер, отдающий уже открытую сессию."""

    def __init__(self, session):
        self._session = session

    async def __aenter__(self):
        return self._session

    async def __aexit__(self, *exc):
        return False


async def test_worker_failure_marks_failed(session, monkeypatch):
    req = Request(id=uuid.uuid4(), status=RequestStatus.queued, text="boom")
    session.add(req)
    await session.commit()

    monkeypatch.setattr(tasks.random, "random", lambda: 0.0)
    monkeypatch.setattr(tasks.settings, "worker_max_tries", 1)
    monkeypatch.setattr(tasks, "SessionLocal", lambda: _SessionCtx(session))

    # на последней попытке воркер не бросает исключение, а помечает failed
    await tasks.process_request({"job_try": 1}, str(req.id))

    await session.refresh(req)
    assert req.status == RequestStatus.failed
    assert req.error_reason is not None
    assert "simulated worker failure" in req.error_reason


async def test_worker_retry_on_first_try(session, monkeypatch):
    req = Request(id=uuid.uuid4(), status=RequestStatus.queued, text="retry")
    session.add(req)
    await session.commit()

    monkeypatch.setattr(tasks.random, "random", lambda: 0.0)
    monkeypatch.setattr(tasks.settings, "worker_max_tries", 3)
    monkeypatch.setattr(tasks, "SessionLocal", lambda: _SessionCtx(session))

    # на первой попытке из трёх — Retry
    with pytest.raises(Retry):
        await tasks.process_request({"job_try": 1}, str(req.id))

    await session.refresh(req)
    assert req.status == RequestStatus.queued