"""
API-схемы модуля авторизации.

Pydantic v2 модели для валидации входных данных
и формирования ответов. Разделение запросов и ответов
обеспечивает чёткий контракт API.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """Запрос на регистрацию нового пользователя."""
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    """Запрос на авторизацию."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Ответ с JWT-токеном."""
    access_token: str
    token_type: str = "bearer"


class AuthAccountRead(BaseModel):
    """Схема чтения учётной записи (для внутренних нужд)."""
    id: uuid.UUID
    email: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
