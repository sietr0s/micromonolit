"""
Репозиторий пользователей.

Расширяет BaseRepository специфичным запросом get_by_auth_id.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.base.repository import BaseRepository
from src.modules.users.models import UserProfile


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
