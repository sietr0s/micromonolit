"""
API-схемы модуля Telegram-клиентов.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

# --- Запросы авторизации ---

class PhoneRequest(BaseModel):
    """Шаг 1: отправка номера телефона для получения SMS-кода."""
    phone: str = Field(max_length=20)


class CodeRequest(BaseModel):
    """Шаг 2: ввод SMS-кода подтверждения."""
    account_id: uuid.UUID
    code: str = Field(max_length=10)


class PasswordRequest(BaseModel):
    """Шаг 3: ввод пароля облачного шифрования (2FA)."""
    account_id: uuid.UUID
    password: str


# --- Ответы авторизации ---

class AuthStep1Response(BaseModel):
    """Ответ после отправки номера телефона."""
    account_id: uuid.UUID
    status: str = "code_sent"


class AuthStep2Response(BaseModel):
    """Ответ после ввода SMS-кода."""
    account_id: uuid.UUID
    status: str  # "connected" или "2fa_required"


class AuthStep3Response(BaseModel):
    """Ответ после ввода 2FA пароля."""
    account_id: uuid.UUID
    status: str = "connected"


# --- Чтение ---

class AccountRead(BaseModel):
    """Схема чтения Telegram-аккаунта."""
    id: uuid.UUID
    auth_id: uuid.UUID
    phone: str
    is_connected: bool
    first_name: str | None = None
    last_name: str | None = None
    username: str | None = None
    telegram_id: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MediaItem(BaseModel):
    """Элемент media в сообщении — заложено на будущее."""
    type: str  # "photo", "voice", "video", "document" и т.д.
    id: str    # Telegram file_id


class ChatRead(BaseModel):
    """Схема чтения чата из Telegram API."""
    id: int
    name: str | None = None
    chat_type: str  # "private", "group", "channel"
    username: str | None = None


class MessageRead(BaseModel):
    """Схема чтения сообщения из Telegram API."""
    id: int
    chat_id: int
    sender_id: int | None = None
    text: str | None = None
    media: list[MediaItem] = Field(default_factory=list)
    date: datetime
