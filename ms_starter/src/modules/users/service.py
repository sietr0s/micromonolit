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
from src.modules.users.constants import ERROR_MESSAGES
from src.modules.users.repository import TelegramRepository, UserRepository
from src.modules.users.schemas.api import TelegramCreate, UserCreate, UserUpdate
from src.modules.users.schemas.events import ProfileCreated, ProfileDeleted, ProfileUpdated


class UserService(BaseService[UserRepository]):
    """
    Сервис управления профилями пользователей.

    Не зависит от модуля auth — получает auth_id
    из JWT-токена через зависимости FastAPI.
    """

    def __init__(
        self,
        repository: UserRepository,
        telegram_repository: TelegramRepository,
        message_bus: MessageBus,
    ) -> None:
        super().__init__(repository)
        self.telegram_repository = telegram_repository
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
            raise ConflictError(detail=ERROR_MESSAGES["profile_already_exists"])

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
            raise NotFoundError(detail=ERROR_MESSAGES["profile_not_found"])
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

    async def create_telegram_profile(
        self,
        session: AsyncSession,
        auth_id: uuid.UUID,
        telegram_id: str,
        telegram_username: str | None = None,
        telegram_first_name: str | None = None,
        telegram_last_name: str | None = None,
    ) -> Telegram:
        """
        Создать Telegram-профиль и связать с UserProfile.

        Args:
            session:сессия БД
            auth_id: ID профиля пользователя
            telegram_id: уникальный ID из Telegram
            telegram_username: @username (опционально)
            telegram_first_name: имя (опционально)
            telegram_last_name: фамилия (опционально)

        Returns:
            Созданный Telegram-аккаунт

        Raises:
            ConflictError: если telegram_id уже зарегистрирован
            NotFoundError: если UserProfile не найден
        """
        # Проверить, есть ли уже Telegram
        existing = await self.telegram_repository.get_by_telegram_id(session, telegram_id)
        if existing:
            raise ConflictError(detail="Telegram-аккаунт уже привязан")

        # Создать Telegram
        telegram = await self.telegram_repository.create(session, {
            "telegram_id": telegram_id,
            "telegram_username": telegram_username,
            "telegram_first_name": telegram_first_name,
            "telegram_last_name": telegram_last_name,
        })

        # Найти UserProfile
        profile = await self.repository.get_by_auth_id(session, auth_id)
        if not profile:
            raise NotFoundError(detail="Профиль пользователя не найден")

        # Связать через foreign key
        profile.telegram_id = telegram.id
        await session.commit()
        await session.refresh(profile)

        return telegram

    async def get_profile_with_telegram(
        self,
        session: AsyncSession,
        auth_id: uuid.UUID,
    ) -> tuple[UserProfile | None, Telegram | None]:
        """
        Получить профиль с подгруженным Telegram.

        Returns:
            Кортеж (UserProfile, Telegram | None)
        """
        from sqlalchemy.orm import selectinload

        stmt = (
            select(UserProfile)
            .options(selectinload(UserProfile.telegram))
            .where(UserProfile.auth_id == auth_id)
        )
        result = await session.execute(stmt)
        profile = result.scalar_one_or_none()

        telegram = profile.telegram if profile else None
        return profile, telegram
