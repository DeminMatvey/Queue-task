from app.config import get_settings

settings = get_settings()

_MOCK_CATEGORIES = ["general", "billing", "tech", "other"]


async def categorize(text: str) -> str:
    """Мок-категоризация. Реальный LLM добавим в бонусном блоке."""
    if settings.use_mock_llm or not settings.llm_api_key:
        # детерминированно, чтобы тесты были стабильны
        return _MOCK_CATEGORIES[len(text) % len(_MOCK_CATEGORIES)]
    return "other"