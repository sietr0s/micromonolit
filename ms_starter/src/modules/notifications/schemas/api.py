"""
API-схемы модуля нотификаций.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

# --- Шаблоны ---

class TemplateCreate(BaseModel):
    """Создание шаблона уведомления."""
    name: str = Field(max_length=100)
    channel: str = Field(max_length=20, default="email")
    subject_template: str | None = None
    body_template: str
    is_active: bool = True


class TemplateRead(BaseModel):
    """Чтение шаблона уведомления."""
    id: uuid.UUID
    name: str
    channel: str
    subject_template: str | None = None
    body_template: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TemplateUpdate(BaseModel):
    """Обновление шаблона (partial update)."""
    name: str | None = Field(default=None, max_length=100)
    channel: str | None = Field(default=None, max_length=20)
    subject_template: str | None = None
    body_template: str | None = None
    is_active: bool | None = None


# --- Лог ---

class NotificationLogRead(BaseModel):
    """Чтение записи лога уведомлений."""
    id: uuid.UUID
    auth_id: uuid.UUID
    channel: str
    template_name: str
    recipient: str
    subject: str | None = None
    body: str
    status: str
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
