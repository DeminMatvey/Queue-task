from arq.connections import RedisSettings

from app.config import get_settings
from app.worker.tasks import process_request

settings = get_settings()


async def on_startup(ctx) -> None:
    ctx["settings"] = settings


async def on_shutdown(ctx) -> None:
    return None


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    functions = [process_request]
    max_tries = settings.worker_max_tries
    on_startup = on_startup
    on_shutdown = on_shutdown