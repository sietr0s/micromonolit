"""
Репозиторий авторизации.

Расширяет BaseRepository специфичным запросом get_by_email.
При выносе модуля auth в микросервис — единственный файл,
требующий замены (на HTTP-клиент к другому сервису).
"""


from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.base.repository import BaseRepository
from src.modules.auth.models import AuthAccount


class AuthRepository(BaseRepository[AuthAccount]):
    """Репозиторий для работы с учётными записями авторизации."""

    def __init__(self) -> None:
        super().__init__(AuthAccount)

    async def get_by_email(
        self, session: AsyncSession, email: str
    ) -> AuthAccount | None:
        """Найти учётную запись по email. Используется при логине."""
        stmt = select(AuthAccount).where(AuthAccount.email == email)
        result = await session.execute(stmt)
        return result.scalars().first()
