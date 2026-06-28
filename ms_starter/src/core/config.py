"""
Централизованная конфигурация приложения.

Используем pydantic-settings для валидации и загрузки
переменных окружения. Единая точка входа для всех настроек —
избегаем разбросанных os.getenv() по коду.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Настройки приложения, загружаемые из .env или переменных окружения."""

    # БД
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/modular_monolith"
    DATABASE_POOL_SIZE: int = 5

    # JWT
    JWT_SECRET_KEY: str = "super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15

    # Шина сообщений: "in_memory" или "kafka"
    MESSAGE_BUS: str = "in_memory"

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_GROUP_ID: str = "modular-monolith"

    # Приложение
    APP_TITLE: str = "Modular Monolith"
    DEBUG: bool = False
    PORT: int = 8000

    # Internal API (межмодульное взаимодействие)
    INTERNAL_API_BASE_URL: str = "http://localhost:8000/internal"

    # Telegram (Telethon)
    TG_API_ID: int = 0
    TG_API_HASH: str = ""
    TG_SESSION_DIR: str = "sessions"

    # SMTP
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_FROM_EMAIL: str = "noreply@example.com"
    SMTP_FROM_NAME: str = "App"

    # Шаблоны
    TEMPLATES_DIR: str = "templates"

    # Media
    MEDIA_STORAGE_PROVIDER: str = "local"    # "local" | "s3"
    MEDIA_STORAGE_PATH: str = "uploads"      # для LocalStorage
    MEDIA_MAX_SIZE_MB: int = 50              # лимит загрузки

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


# Глобальный экземпляр настроек — импортируется во всех модулях
settings = Settings()
