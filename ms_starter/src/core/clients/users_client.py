"""
Клиент для прямого вызова сервиса пользователей.

Использует DI для получения сервиса и вызывает методы напрямую,
без HTTP-запросов. Для межмодульного взаимодействия в модульном монолите.
"""

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.modules.users.repository import UserRepository, TelegramRepository
from src.modules.users.service import UserService
from src.bus.in_memory.producer import InMemoryProducer

logger = logging.getLogger(__name__)


class UsersClient:
    """
    Клиент для вызова методов UserService напрямую.

    Создаёт сервис напрямую (не через Depends), чтобы
    можно было вызывать из обработчиков шины.
    """

    def __init__(self, message_bus=None):
        """
        Args:
            message_bus: Опциональная шина сообщений. Если None — создаётся новая.
        """
        self._message_bus = message_bus
        self._user_service = UserService(
            repository=UserRepository(),
            telegram_repository=TelegramRepository(),
            message_bus=message_bus or InMemoryProducer(),
        )

    async def resolve_email_by_auth_id(
        self,
        auth_id: uuid.UUID,
    ) -> str | None:
        """
        Резолвить email по auth_id через прямой вызов сервиса.

        Args:
            auth_id: Идентификатор пользователя из модуля auth.

        Returns:
            Email пользователя или None, если не найден.
        """
        try:
            async for session in get_session():
                profile = await self._user_service.get_profile(session, auth_id)
                return getattr(profile, "email", None) if profile else None
        except Exception:
            logger.exception("Ошибка при резолве email для auth_id: %s", auth_id)
            return None

    async def get_profile(self, auth_id: uuid.UUID):
        """
        Получить профиль пользователя по auth_id.

        Args:
            auth_id: Идентификатор пользователя из модуля auth.

        Returns:
            Объект профиля или None.
        """
        try:
            async for session in get_session():
                return await self._user_service.get_profile(session, auth_id)
        except Exception:
            logger.exception("Ошибка при получении профиля для auth_id: %s", auth_id)
            return None

    async def create_profile(
        self,
        auth_id: uuid.UUID,
        first_name: str | None = None,
        session: AsyncSession | None = None,
    ) -> bool:
        """
        Создать профиль пользователя.

        Args:
            auth_id: Идентификатор пользователя.
            first_name: Имя.
            session: Опциональная сессия.

        Returns:
            True если создан, False при ошибке.
        """
        try:
            if session is not None:
                await self._user_service.create_user_profile(
                    session, auth_id, {"first_name": first_name}
                )
                return True

            async for s in get_session():
                await self._user_service.create_user_profile(
                    s, auth_id, {"first_name": first_name}
                )
                return True
        except Exception:
            logger.exception(
                "Ошибка при создании профиля для auth_id: %s", auth_id
            )
            return False
