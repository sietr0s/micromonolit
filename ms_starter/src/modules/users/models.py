"""
Модель профиля пользователя.

UserProfile отделён от AuthAccount — это ключевое решение
для Modular Monolith. При выносе модуля users в отдельный
микросервис, профиль полностью независим от авторизации.
"""

import uuid

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.base.model import BaseModel


class UserProfile(BaseModel):
    """
    Профиль пользователя.

    auth_id — обычный UUID без ForeignKey.
    Модули не имеют связей на уровне БД — полная изоляция.
    При выносе в микросервис auth_id остаётся идентификатором
    пользователя из сервиса авторизации.
    """

    __tablename__ = "user_profile"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    # Обычный UUID — без ForeignKey к auth_account.
    # Модули изолированы: каждый может работать в отдельной БД.
    auth_id: Mapped[uuid.UUID] = mapped_column(
        unique=True,
        index=True,
        nullable=False,
    )
    first_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    last_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    avatar_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    bio: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
