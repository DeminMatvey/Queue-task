from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    secret_key: str = "change-me"

    database_url: str = "postgresql+asyncpg://app:app@db:5432/app"
    redis_url: str = "redis://redis:6379/0"

    worker_max_tries: int = 3
    worker_min_seconds: int = 2
    worker_max_seconds: int = 5
    worker_fail_rate: float = 0.2

    use_mock_llm: bool = True
    llm_api_key: str = ""
    llm_timeout_seconds: int = 5
    llm_max_input_chars: int = 2000


@lru_cache
def get_settings() -> Settings:
    return Settings()