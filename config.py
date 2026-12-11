from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    BOT_TOKEN: str = "ВАШ_ТОКЕН_БОТА"
    DB_URL: str = "sqlite+aiosqlite:///planner.db"
    
    # Лимиты для бесплатного тарифа
    FREE_MAX_TASKS_PER_PERIOD: int = 5
    FREE_MAX_NOTES: int = 10
    
    # Цена подписки (например, в Telegram Stars или рублях)
    PREMIUM_PRICE_STARS: int = 100

settings = Settings()
