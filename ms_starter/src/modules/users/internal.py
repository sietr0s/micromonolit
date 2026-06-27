"""
Внутренние роуты модуля users.

Доступны только внутри кластера (network-level).
Без JWT-авторизации — доступ ограничивается
Docker network / k8s NetworkPolicy.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.base.filters import parse_filters
from src.core.dependencies import get_db_session, get_user_service
from src.modules.users.schemas.api import UserRead
from src.modules.users.service import UserService

router = APIRouter()


@router.get(
    "/",
    response_model=list[UserRead],
    summary="[Internal] Получить пользователей с фильтрацией",
)
async def get_users(
    filters: list[str] = Query(default_factory=list, description="field+operator+value"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    session: AsyncSession = Depends(get_db_session),
    user_service: UserService = Depends(get_user_service),
) -> list[UserRead]:
    """
    Внутренний эндпоинт для межмодульного взаимодействия.

    Фильтры: `filters=field+eq+value`.
    Операторы: eq, ne, gt, ge, lt, le, like, ilike, in.

    Примеры:
        GET /internal/users/?filters=auth_id+eq+550e8400-...
        GET /internal/users/?filters=email+eq+test@test.com
    """
    parsed = parse_filters(filters)
    return await user_service.get_users(session, parsed, skip, limit)
