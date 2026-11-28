import os
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool  # добавьте импорт

# Тестовая БД в том же контейнере Postgres
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://app:app@db:5432/app_test",
)
ADMIN_DB_URL = "postgresql+asyncpg://app:app@db:5432/app"

# до импорта app.* — чтобы настройки не перетёрли DATABASE_URL
os.environ["DATABASE_URL"] = TEST_DB_URL

from app.api.deps import get_arq_pool, get_session  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Request  # noqa: E402,F401


class FakeArq:
    """Заглушка ARQ pool: складывает enqueue в список, ничего не выполняет."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, tuple]] = []

    async def enqueue_job(self, name: str, *args):
        self.jobs.append((name, args))

        class _Job:
            job_id = str(uuid.uuid4())

        return _Job()


@pytest_asyncio.fixture(scope="session")
async def _create_test_db() -> AsyncIterator[None]:
    admin_engine = create_async_engine(ADMIN_DB_URL, isolation_level="AUTOCOMMIT")
    async with admin_engine.connect() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = 'app_test'")
        )
        if not exists:
            await conn.execute(text("CREATE DATABASE app_test"))
    await admin_engine.dispose()
    yield


@pytest_asyncio.fixture(scope="session")
async def engine(_create_test_db):
    eng = create_async_engine(
        TEST_DB_URL,
        pool_pre_ping=True,
        poolclass=NullPool,  # ключевое: отключить пул соединений
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session(engine) -> AsyncIterator[AsyncSession]:
    maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with maker() as s:
        yield s
        await s.rollback()


@pytest_asyncio.fixture
async def client(engine) -> AsyncIterator[AsyncClient]:
    maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    fake_arq = FakeArq()

    async def _get_session() -> AsyncIterator[AsyncSession]:
        async with maker() as s:
            yield s

    app.dependency_overrides[get_session] = _get_session
    app.dependency_overrides[get_arq_pool] = lambda: fake_arq

    # lifespan не запускаем (ARQ pool не нужен — он замокан)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.fake_arq = fake_arq  # type: ignore[attr-defined]
        yield ac

    app.dependency_overrides.clear()