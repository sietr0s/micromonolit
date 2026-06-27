"""
Модель учётной записи авторизации.

AuthAccount — отдельная модель от UserProfile.
Это разделение позволяет модулю auth работать независимо:
при выносе в микросервис auth не нужен доступ к данным профиля.
"""

import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.base.model import BaseModel


class AuthAccount(BaseModel):
    """
    Учётная запись авторизации.

    Хранит email, хэш пароля и роль (user/admin) — минимум данных,
    необходимый для аутентификации и авторизации.
    Данные профиля (имя, аватар и т.д.) — в модуле users.
    """

    __tablename__ = "auth_account"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="user",
    )
