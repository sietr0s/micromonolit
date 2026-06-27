"""
Сервис пользователей.

Содержит бизнес-логику управления профилями.
Модуль users полностью изолирован от auth —
auth_id приходит из JWT-токена через зависимости FastAPI,
а не из схемы запроса.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.base.filters import Filter
from src.base.service import BaseService
from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics
from src.core.exceptions import ConflictError, NotFoundError
from src.modules.users.repository import UserRepository
from src.modules.users.schemas.api import UserCreate, UserUpdate
from src.modules.users.schemas.events import ProfileCreated, ProfileDeleted, ProfileUpdated


class UserService(BaseService[UserRepository]):
    """
    Сервис управления профилями пользователей.

    Не зависит от модуля auth — получает auth_id
    из JWT-токена через зависимости FastAPI.
    """

    def __init__(self, repository: UserRepository, message_bus: MessageBus) -> None:
        super().__init__(repository)
        self.message_bus = message_bus

    async def create_user_profile(
        self,
        session: AsyncSession,
        auth_id: uuid.UUID,
        data: UserCreate,
    ) -> None:
        """
        Создать профиль пользователя.

        auth_id пробрасывается из JWT-токена (не из схемы!).
        data содержит опциональные поля профиля (first_name и т.д.).
        """
        existing = await self.repository.get_by_auth_id(session, auth_id)
        if existing:
            raise ConflictError(detail="Профиль для данного пользователя уже существует")

        # Объединяем auth_id из токена с данными из схемы
        values = data.model_dump(exclude_unset=True)
        values["auth_id"] = auth_id
        profile = await self.repository.create(session, values)

        # Публикуем событие о создании профиля
        event = ProfileCreated(auth_id=auth_id, profile_id=profile.id)
        await self.message_bus.publish(BusTopics.PROFILE_CREATED, event.to_bus_dict())

    async def get_profile(
        self, session: AsyncSession, auth_id: uuid.UUID
    ):
        """Получить профиль по auth_id. Raise NotFoundError если не найден."""
        profile = await self.repository.get_by_auth_id(session, auth_id)
        if not profile:
            raise NotFoundError(detail="Профиль пользователя не найден")
        return profile

    async def update_profile(
        self,
        session: AsyncSession,
        auth_id: uuid.UUID,
        data: UserUpdate,
    ):
        """
        Обновить профиль пользователя.

        Определяет, какие поля реально изменились,
        и публикует событие ProfileUpdated с их списком.
        """
        profile = await self.get_profile(session, auth_id)

        # Определяем изменённые поля до обновления
        update_data = data.model_dump(exclude_unset=True)
        fields_updated = [
            field for field in update_data
            if getattr(profile, field, None) != update_data[field]
        ]

        profile = await self.repository.update(session, profile, data)

        # Публикуем событие только если были реальные изменения
        if fields_updated:
            event = ProfileUpdated(
                auth_id=auth_id,
                profile_id=profile.id,
                fields_updated=fields_updated,
            )
            await self.message_bus.publish(BusTopics.PROFILE_UPDATED, event.to_bus_dict())

        return profile

    async def delete_profile(
        self, session: AsyncSession, auth_id: uuid.UUID
    ) -> None:
        """Удалить профиль пользователя по auth_id."""
        profile = await self.get_profile(session, auth_id)

        # Публикуем событие об удалении профиля
        event = ProfileDeleted(auth_id=auth_id, profile_id=profile.id)
        await self.message_bus.publish(BusTopics.PROFILE_DELETED, event.to_bus_dict())

        await self.repository.delete(session, profile)

    async def get_users(
        self,
        session: AsyncSession,
        filters: list[Filter] | None = None,
        skip: int = 0,
        limit: int = 100,
    ):
        """Получить список пользователей с фильтрацией (для внутренних роутов)."""
        return await self.repository.get_list(session, filters, skip, limit)
