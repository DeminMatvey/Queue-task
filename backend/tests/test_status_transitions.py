import uuid

import pytest

from app.models.request import Request, RequestStatus
from app.services import request_service


@pytest.mark.parametrize(
    ("current", "target", "ok"),
    [
        (RequestStatus.queued, RequestStatus.processing, True),
        (RequestStatus.processing, RequestStatus.done, True),
        (RequestStatus.processing, RequestStatus.failed, True),
        (RequestStatus.done, RequestStatus.processing, False),
        (RequestStatus.failed, RequestStatus.processing, False),
        (RequestStatus.queued, RequestStatus.done, False),
    ],
)
async def test_transitions(session, current, target, ok):
    req = Request(id=uuid.uuid4(), status=current, text="t")
    session.add(req)
    await session.commit()

    if ok:
        updated = await request_service.transition(session, req, target)
        assert updated.status == target
    else:
        with pytest.raises(request_service.InvalidTransitionError):
            await request_service.transition(session, req, target)