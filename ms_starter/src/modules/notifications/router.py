"""
Роутер модуля нотификаций.

CRUD шаблонов и просмотр истории уведомлений.
"""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db_session, get_notification_service
from src.modules.notifications.schemas.api import (
    NotificationLogRead,
    TemplateCreate,
    TemplateRead,
    TemplateUpdate,
)
from src.modules.notifications.service import NotificationService

router = APIRouter()


# --- Шаблоны ---


@router.post(
    "/templates/",
    response_model=TemplateRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать шаблон уведомления",
)
async def create_template(
    data: TemplateCreate,
    session: AsyncSession = Depends(get_db_session),
    service: NotificationService = Depends(get_notification_service),
) -> TemplateRead:
    return await service.create_template(session, data)


@router.get(
    "/templates/",
    response_model=list[TemplateRead],
    summary="Список шаблонов",
)
async def get_templates(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    session: AsyncSession = Depends(get_db_session),
    service: NotificationService = Depends(get_notification_service),
) -> list[TemplateRead]:
    return await service.get_templates(session, skip, limit)


@router.get(
    "/templates/{template_id}",
    response_model=TemplateRead,
    summary="Получить шаблон по ID",
)
async def get_template(
    template_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    service: NotificationService = Depends(get_notification_service),
) -> TemplateRead:
    return await service.get_template(session, template_id)


@router.patch(
    "/templates/{template_id}",
    response_model=TemplateRead,
    summary="Обновить шаблон",
)
async def update_template(
    template_id: uuid.UUID,
    data: TemplateUpdate,
    session: AsyncSession = Depends(get_db_session),
    service: NotificationService = Depends(get_notification_service),
) -> TemplateRead:
    return await service.update_template(session, template_id, data)


@router.delete(
    "/templates/{template_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить шаблон",
)
async def delete_template(
    template_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    service: NotificationService = Depends(get_notification_service),
) -> None:
    await service.delete_template(session, template_id)


# --- История ---


@router.get(
    "/history/",
    response_model=list[NotificationLogRead],
    summary="История уведомлений (только для администраторов)",
)
async def get_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_db_session),
    service: NotificationService = Depends(get_notification_service),
) -> list[NotificationLogRead]:
    return await service.get_history(session, skip, limit)
