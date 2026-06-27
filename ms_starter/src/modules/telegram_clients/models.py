"""
Модель Telegram-аккаунта.

Хранит данные для подключения к Telegram через Telethon.
auth_id — связь с модулем auth через обычный UUID (без ForeignKey).
"""

import uuid

from sqlalchemy import BigInteger, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from src.base.model import BaseModel


class TelegramAccount(BaseModel):
    """
    Telegram-аккаунт пользователя.

    session_file — путь к SQLite session-файлу Telethon.
    is_connected — отражает состояние подключения (может устареть).
    """

    __tablename__ = "telegram_account"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    # Связь с модулем auth — обычный UUID, без ForeignKey
    auth_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
        index=True,
    )
    phone: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    session_file: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    is_connected: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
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
    username: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    telegram_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )
