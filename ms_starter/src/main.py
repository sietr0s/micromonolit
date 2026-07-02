"""
Точка входа приложения.

Инициализирует шину сообщений (in-memory или Kafka),
TelegramClientManager, подключает роутеры модулей,
настраивает жизненный цикл.
Модули изолированы — связаны только через шину сообщений.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.base.model import Base
from src.bus.in_memory.consumer import InMemoryConsumer
from src.bus.in_memory.producer import InMemoryProducer
from src.bus.kafka.consumer import KafkaConsumerRouter
from src.bus.kafka.producer import KafkaProducerBus
from src.core.config import settings
from src.core.database import engine
from src.core.exceptions import AppException
from src.modules.auth.routers import internal_router as auth_internal_router
from src.modules.auth.routers import public_router as auth_router
from src.modules.media.routers import internal_router as media_internal_router
from src.modules.media.routers import public_router as media_router
from src.modules.notifications.handlers import (
    register_handlers as register_notification_handlers,
)
from src.modules.notifications.routers import internal_router as notifications_internal_router
from src.modules.notifications.routers import public_router as notifications_router
from src.modules.telegram_clients.client_manager import TelegramClientManager
from src.modules.telegram_clients.handlers import (
    register_handlers as register_tg_handlers,
)
from src.modules.telegram_clients.routers import internal_router as tg_internal_router
from src.modules.telegram_clients.routers import public_router as tg_router
from src.modules.users.handlers import register_handlers
from src.modules.users.routers import internal_router as users_internal_router
from src.modules.users.routers import public_router as users_router

logger = logging.getLogger(__name__)

# Выбор реализации шины сообщений на основе конфигурации.
if settings.MESSAGE_BUS == "kafka":
    producer = KafkaProducerBus()
else:
    producer = InMemoryProducer()

# TelegramClientManager — singleton для управления Telethon-клиентами.
# Инициализируется с шиной сообщений для публикации входящих событий.
client_manager = TelegramClientManager(message_bus=producer)

# Регистрация обработчиков событий на шину.
register_handlers(producer)
# Передаём client_manager явно — он не в DI-контейнере
register_tg_handlers(producer, client_manager)

# Регистрация обработчиков notifications
async def _notification_service_factory():
    """Фабрика (session, service) для обработчиков шины."""
    from src.core.database import async_session_factory
    from src.modules.notifications.providers.smtp import SmtpProvider
    from src.modules.notifications.repository import (
        NotificationLogRepository,
        NotificationTemplateRepository,
    )
    from src.modules.notifications.service import NotificationService

    session = async_session_factory()
    service = NotificationService(
        template_repo=NotificationTemplateRepository(),
        log_repo=NotificationLogRepository(),
        provider=SmtpProvider(),
    )
    return session, service


register_notification_handlers(producer, _notification_service_factory)

# Создание консьюмера с реестром подписчиков от продюсера
if settings.MESSAGE_BUS == "kafka":
    consumer = KafkaConsumerRouter(producer.get_subscribers())
else:
    consumer = InMemoryConsumer(producer.get_subscribers())


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Жизненный цикл приложения.

    Startup:
    1. Запуск шины сообщений (продюсер + консьюмер)
    2. Создание таблиц в БД (при необходимости)
    3. Подключение Telegram-аккаунтов из БД

    Shutdown:
    1. Отключение Telegram-клиентов
    2. Остановка консьюмера
    3. Остановка продюсера
    """
    # Startup
    await producer.start()
    await consumer.start()

    # Создаём таблицы (в проде — через Alembic миграции)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Создаём папку для загрузок если LocalStorage
    if settings.MEDIA_STORAGE_PROVIDER == "local":
        from src.modules.media.storage.local import LocalStorage

        LocalStorage().ensure_base_path()

    # Подключаем все ранее авторизованные Telegram-аккаунты
    await _restore_tg_sessions()

    logger.info("Приложение запущено, шина: %s", settings.MESSAGE_BUS)

    yield

    # Shutdown
    await client_manager.stop_all()
    await consumer.stop()
    await producer.stop()
    logger.info("Приложение остановлено")


async def _restore_tg_sessions() -> None:
    """Восстановление подключений Telegram-аккаунтов при старте."""
    from sqlalchemy import select

    from src.core.database import async_session_factory
    from src.modules.telegram_clients.models import TelegramAccount

    async with async_session_factory() as session:
        stmt = select(TelegramAccount).where(
            TelegramAccount.is_connected.is_(True)
        )
        result = await session.execute(stmt)
        accounts = result.scalars().all()

    for account in accounts:
        try:
            await client_manager.connect_account(account.id)
        except Exception:
            logger.exception(
                "Не удалось подключить Telegram-аккаунт %s", account.id
            )


# Создание FastAPI-приложения
app = FastAPI(
    title=settings.APP_TITLE,
    debug=settings.DEBUG,
    lifespan=lifespan,
)


# Глобальный обработчик исключений приложения
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """Единый формат ошибок для всех AppException."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


# Подключение роутеров модулей.
# Каждый модуль — независимый «микросервис» с собственным префиксом.
app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(auth_internal_router, prefix="/internal/auth", tags=["Internal"])
app.include_router(users_router, prefix="/users", tags=["Users"])
app.include_router(users_internal_router, prefix="/internal/users", tags=["Internal"])
app.include_router(
    notifications_router, prefix="/notifications", tags=["Notifications"]
)
app.include_router(
    notifications_internal_router, prefix="/internal/notifications", tags=["Internal"]
)
app.include_router(
    tg_router, prefix="/telegram", tags=["TelegramClients"]
)
app.include_router(
    tg_internal_router, prefix="/internal/telegram", tags=["Internal"]
)
app.include_router(media_router, prefix="/media", tags=["Media"])
app.include_router(media_internal_router, prefix="/internal/media", tags=["Internal"])
