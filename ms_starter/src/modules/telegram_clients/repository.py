"""
Репозиторий Telegram-аккаунтов.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.base.repository import BaseRepository
from src.modules.telegram_clients.models import TelegramAccount


class TelegramAccountRepository(BaseRepository[TelegramAccount]):
    """Репозиторий для работы с Telegram-аккаунтами."""

    def __init__(self) -> None:
        super().__init__(TelegramAccount)

    async def get_by_auth_id(
        self, session: AsyncSession, auth_id: uuid.UUID
    ) -> list[TelegramAccount]:
        """Получить все Telegram-аккаунты пользователя."""
        stmt = select(TelegramAccount).where(TelegramAccount.auth_id == auth_id)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def get_connected_accounts(
        self, session: AsyncSession
    ) -> list[TelegramAccount]:
        """Получить все подключённые аккаунты (для загрузки при старте)."""
        stmt = select(TelegramAccount).where(TelegramAccount.is_connected.is_(True))
        result = await session.execute(stmt)
        return list(result.scalars().all())
