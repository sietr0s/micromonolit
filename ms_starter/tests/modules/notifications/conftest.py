"""Фикстуры для тестов модуля notifications."""

import pytest_asyncio
from sqlalchemy import text

from src.base.model import Base
from tests.conftest import test_engine


@pytest_asyncio.fixture(autouse=True)
async def create_all_tables():
    """Создаёт все таблицы для тестов notifications."""
    async with test_engine.begin() as conn:
        # Создаём все таблицы
        await conn.run_sync(Base.metadata.create_all)
        
        # Включаем foreign keys для SQLite
        await conn.execute(text("PRAGMA foreign_keys=ON"))
    
    yield
