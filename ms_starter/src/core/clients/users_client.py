"""
Клиент для прямого вызова сервиса пользователей.

Использует DI для получения сервиса и вызывает методы напрямую,
без HTTP-запросов. Для межмодульного взаимодействия в модульном монолите.
"""

import logging
import uuid

from src.core.database import get_session

logger = logging.getLogger(__name__)


class UsersClient:
    """
    Клиент для вызова методов UserService напрямую.

    Получает сервис через фабрику зависимостей FastAPI.
    Session создаётся и закрывается внутри каждого метода.
    """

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
        from src.core.dependencies import get_user_service

        try:
            service = get_user_service()
            async for session in get_session():
                profile = await service.get_profile(session, auth_id)
                # Профиль имеет поле email (из User)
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
        from src.core.dependencies import get_user_service

        try:
            service = get_user_service()
            async for session in get_session():
                return await service.get_profile(session, auth_id)
        except Exception:
            logger.exception("Ошибка при получении профиля для auth_id: %s", auth_id)
            return None
