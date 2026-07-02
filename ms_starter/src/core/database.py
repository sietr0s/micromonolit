"""
Настройка подключения к PostgreSQL через SQLAlchemy 2.0 (async).

Асинхронный движок и сессия — основа для всех операций с БД.
Используем asyncpg как драйвер — он быстрее psycopg2 для I/O-bound нагрузки.
"""

from contextvars import ContextVar
from typing import Optional

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.core.config import settings

# Context variable для хранения сессии в текущем контексте выполнения
_db_session_context: ContextVar[Optional[AsyncSession]] = ContextVar(
    "_db_session_context", default=None
)


def get_db_session_context() -> Optional[AsyncSession]:
    """Получить текущую сессию из контекста выполнения."""
    return _db_session_context.get()


def set_db_session_context(session: AsyncSession) -> None:
    """Установить сессию в контекст выполнения."""
    _db_session_context.set(session)


def reset_db_session_context() -> None:
    """Очистить сессию из контекста."""
    _db_session_context.set(None)


# Создаём асинхронный движок.
# pool_size ограничивает количество одновременных подключений.
engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    echo=settings.DEBUG,
)

# Фабрика сессий — каждая сессия привязана к движку.
# expire_on_commit=False — объекты доступны после коммита без повторного запроса.
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncSession:
    """
    Асинхронный генератор сессий.

    Используется как зависимость в FastAPI (Depends).
    Сессия автоматически закрывается после завершения запроса.
    """
    async with async_session_factory() as session:
        set_db_session_context(session)
        try:
            yield session
        finally:
            reset_db_session_context()
