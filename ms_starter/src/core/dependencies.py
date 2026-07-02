"""
Зависимости FastAPI (Depends).

Централизованное место для внедрения зависимостей.
Каждый модуль получает нужные ему сервисы через DI,
что обеспечивает слабую связанность и тестируемость.

Модули не импортируют друг друга напрямую —
взаимодействие идёт только через шину сообщений.
"""

import uuid
from collections.abc import AsyncGenerator

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.bus.interface import MessageBus
from src.core.database import get_session
from src.core.exceptions import UnauthorizedError
from src.core.security import decode_access_token
from src.modules.auth.repository import AuthRepository
from src.modules.auth.service import AuthService
from src.modules.media.repository import StoredFileRepository
from src.modules.media.service import MediaService
from src.modules.media.storage.base import StorageProvider
from src.modules.notifications.providers.base import NotificationProvider
from src.modules.notifications.providers.smtp import SmtpProvider
from src.modules.notifications.repository import (
    NotificationLogRepository,
    NotificationTemplateRepository,
)
from src.modules.notifications.service import NotificationService
from src.modules.telegram_clients.client_manager import TelegramClientManager
from src.modules.telegram_clients.repository import TelegramAccountRepository
from src.modules.telegram_clients.service import TelegramClientService
from src.modules.users.repository import UserRepository
from src.modules.users.service import UserService

# Схема авторизации — извлекает Bearer-токен из заголовка
security_scheme = HTTPBearer()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Провайдер сессии БД для внедрения через Depends.

    Делегирует создание сессии в database.py,
    здесь — только обёртка для DI-контейнера.
    """
    async for session in get_session():
        yield session


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> uuid.UUID:
    """
    Извлечение ID текущего пользователя из JWT.

    Декодирует токен и возвращает UUID из поля sub.
    Используется как зависимость в защищённых эндпоинтах.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise UnauthorizedError(detail="Токен не содержит идентификатор пользователя")
    try:
        return uuid.UUID(user_id_str)
    except ValueError:
        raise UnauthorizedError(detail="Некорректный идентификатор в токене")


async def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> uuid.UUID:
    """
    Извлечение ID администратора из JWT.

    Проверяет что role=admin, иначе — Forbidden.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id_str = payload.get("sub")
    role = payload.get("role", "user")
    if not user_id_str:
        raise UnauthorizedError(detail="Токен не содержит идентификатор пользователя")
    if role != "admin":
        raise UnauthorizedError(detail="Недостаточно прав")
    try:
        return uuid.UUID(user_id_str)
    except ValueError:
        raise UnauthorizedError(detail="Некорректный идентификатор в токене")


def get_message_bus() -> MessageBus:
    """
    Провайдер шины сообщений.

    Импортирует глобальный producer из main.py.
    При выносе модуля в микросервис — заменяется на Kafka-клиент.
    """
    from src.main import producer

    return producer


def get_user_repository() -> UserRepository:
    """Фабрика репозитория пользователей."""
    return UserRepository()


def get_telegram_account_repository() -> TelegramAccountRepository:
    """Фабрика репозитория Telegram-аккаунтов."""
    return TelegramAccountRepository()


def get_user_service(
    repo: UserRepository = Depends(get_user_repository),
    bus: MessageBus = Depends(get_message_bus),
    telegram_repo: TelegramAccountRepository = Depends(get_telegram_account_repository),
) -> UserService:
    """Фабрика сервиса пользователей с внедрением репозитория, шины и Telegram репозитория."""
    return UserService(repository=repo, message_bus=bus, telegram_repository=telegram_repo)


def get_auth_repository() -> AuthRepository:
    """Фабрика репозитория авторизации."""
    return AuthRepository()


def get_auth_service(
    repo: AuthRepository = Depends(get_auth_repository),
    bus: MessageBus = Depends(get_message_bus),
) -> AuthService:
    """Фабрика сервиса авторизации с внедрением репозитория и шины."""
    return AuthService(repository=repo, message_bus=bus)


def get_telegram_account_repository() -> TelegramAccountRepository:
    """Фабрика репозитория Telegram-аккаунтов."""
    return TelegramAccountRepository()


def get_client_manager() -> TelegramClientManager:
    """
    Провайдер TelegramClientManager.

    Импортирует глобальный client_manager из main.py.
    """
    from src.main import client_manager

    return client_manager


def get_telegram_client_service(
    repo: TelegramAccountRepository = Depends(get_telegram_account_repository),
    bus: MessageBus = Depends(get_message_bus),
    manager: TelegramClientManager = Depends(get_client_manager),
) -> TelegramClientService:
    """Фабрика сервиса Telegram-клиентов."""
    return TelegramClientService(
        repository=repo, message_bus=bus, client_manager=manager
    )


# --- Notifications ---


def get_notification_template_repository() -> NotificationTemplateRepository:
    """Фабрика репозитория шаблонов уведомлений."""
    return NotificationTemplateRepository()


def get_notification_log_repository() -> NotificationLogRepository:
    """Фабрика репозитория логов уведомлений."""
    return NotificationLogRepository()


def get_notification_provider() -> NotificationProvider:
    """Провайдер уведомлений (SMTP по умолчанию)."""
    return SmtpProvider()


def get_notification_service(
    template_repo: NotificationTemplateRepository = Depends(
        get_notification_template_repository
    ),
    log_repo: NotificationLogRepository = Depends(
        get_notification_log_repository
    ),
    provider: NotificationProvider = Depends(get_notification_provider),
) -> NotificationService:
    """Фабрика сервиса нотификаций."""
    return NotificationService(
        template_repo=template_repo,
        log_repo=log_repo,
        provider=provider,
    )


# --- Media ---


def get_stored_file_repository() -> StoredFileRepository:
    """Фабрика репозитория файлов."""
    return StoredFileRepository()


def get_storage_provider() -> StorageProvider:
    """Провайдер хранилища (LocalStorage по умолчанию)."""
    from src.modules.media.storage.local import LocalStorage

    return LocalStorage()


def get_media_service(
    repo: StoredFileRepository = Depends(get_stored_file_repository),
    storage: StorageProvider = Depends(get_storage_provider),
    bus: MessageBus = Depends(get_message_bus),
) -> MediaService:
    """Фабрика сервиса media."""
    return MediaService(repository=repo, storage=storage, message_bus=bus)


# --- Клиенты для межмодульного взаимодействия (прямой вызов без HTTP) ---


def get_users_client(
    session: AsyncSession = Depends(get_db_session),
):
    """
    Фабрика клиента пользователей для прямого вызова сервисов.

    Используется другими модулями для вызова методов UserService без HTTP-запросов.
    """
    from src.core.clients.users_client import UsersClient

    return UsersClient(session=session)


def get_media_client(
    session: AsyncSession = Depends(get_db_session),
):
    """
    Фабрика клиента медиа для прямого вызова сервисов.

    Используется другими модулями для вызова методов MediaService без HTTP-запросов.
    """
    from src.core.clients.media_client import MediaClient

    return MediaClient(session=session)
