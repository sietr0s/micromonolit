"""
Репозиторий пользователей.

Расширяет BaseRepository специфичным запросом get_by_auth_id.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.base.repository import BaseRepository
from src.modules.users.models import Telegram, UserProfile


class UserRepository(BaseRepository[UserProfile]):
    """Репозиторий для работы с профилями пользователей."""

    def __init__(self) -> None:
        super().__init__(UserProfile)

    async def get_by_auth_id(
        self, session: AsyncSession, auth_id: uuid.UUID
    ) -> UserProfile | None:
        """Найти профиль по ID учётной записи авторизации."""
        stmt = select(UserProfile).where(UserProfile.auth_id == auth_id)
        result = await session.execute(stmt)
        return result.scalars().first()


class TelegramRepository(BaseRepository[Telegram]):
    """Репозиторий для работы с Telegram-аккаунтами."""

    def __init__(self) -> None:
        super().__init__(Telegram)

    async def get_by_telegram_id(
        self, session: AsyncSession, telegram_id: str
    ) -> Telegram | None:
        """Найти Telegram-аккаунт по telegram_id."""
        stmt = select(Telegram).where(Telegram.telegram_id == telegram_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_auth_id(
        self, session: AsyncSession, auth_id: uuid.UUID
    ) -> Telegram | None:
        """Найти Telegram-аккаунт по auth_id (через UserProfile)."""
        stmt = (
            select(Telegram)
            .join(UserProfile, UserProfile.telegram_id == Telegram.id)
            .where(UserProfile.auth_id == auth_id)
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_list_with_profiles(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Telegram]:
        """Получить список Telegram-аккаунтов с профилями."""
        stmt = (
            select(Telegram)
            .join(UserProfile, UserProfile.telegram_id == Telegram.id, isouter=True)
            .offset(skip)
            .limit(limit)
        )
        result = await session.execute(stmt)
        return result.scalars().all()
