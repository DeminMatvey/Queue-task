from arq.connections import RedisSettings

from app.config import get_settings

settings = get_settings()


async def process_request(ctx, request_id: str) -> None:
    """Заглушка. Реальная логика появится на шаге воркера."""
    return None


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    functions = [process_request]
    max_tries = settings.worker_max_tries