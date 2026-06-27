"""
Базовый сервис — проксирующий слой над репозиторием.

Сервис содержит бизнес-логику и делегирует персистентность
репозиторию. При выносе модуля в микросервис сервис остаётся
без изменений — меняется только реализация репозитория.
"""

from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from src.base.repository import BaseRepository

# Тип репозитория, с которым работает сервис
RepositoryType = TypeVar("RepositoryType", bound=BaseRepository)


class BaseService(Generic[RepositoryType]):
    """
    Дженерик-сервис, проксирующий вызовы к репозиторию.

    Конкретные сервисы расширяют его специфичными методами
    бизнес-логики (например, register, login).
    """

    def __init__(self, repository: RepositoryType):
        self.repository = repository

    async def get_by_id(
        self, session: AsyncSession, id: object
    ):
        return await self.repository.get_by_id(session, id)

    async def get_all(
        self, session: AsyncSession, skip: int = 0, limit: int = 100
    ):
        return await self.repository.get_all(session, skip, limit)

    async def create(
        self, session: AsyncSession, data: dict
    ):
        return await self.repository.create(session, data)

    async def update(
        self, session: AsyncSession, db_obj, data: dict
    ):
        return await self.repository.update(session, db_obj, data)

    async def delete(
        self, session: AsyncSession, db_obj
    ):
        return await self.repository.delete(session, db_obj)
