"""
Роутер модуля пользователей.

Определяет HTTP-эндпоинты для управления профилем.
auth_id извлекается из JWT-токена — модуль users
не импортирует модуль auth.
"""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_current_user, get_db_session, get_user_service
from src.modules.users.schemas.api import UserCreate, UserRead, UserUpdate
from src.modules.users.service import UserService

router = APIRouter()


@router.post(
    "/",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание профиля пользователя",
)
async def create_profile(
    data: UserCreate,
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    user_service: UserService = Depends(get_user_service),
) -> UserRead:
    """
    Создаёт профиль пользователя.

    auth_id берётся из JWT-токена (авторизованный пользователь).
    В теле запроса можно передать first_name, last_name и т.д.
    """
    await user_service.create_user_profile(session, auth_id, data)
    profile = await user_service.get_profile(session, auth_id)
    return profile


@router.get(
    "/me",
    response_model=UserRead,
    summary="Получение профиля текущего пользователя",
)
async def get_me(
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    user_service: UserService = Depends(get_user_service),
) -> UserRead:
    """Возвращает профиль авторизованного пользователя."""
    profile = await user_service.get_profile(session, auth_id)
    return profile


@router.patch(
    "/me",
    response_model=UserRead,
    summary="Обновление профиля текущего пользователя",
)
async def update_me(
    data: UserUpdate,
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    user_service: UserService = Depends(get_user_service),
) -> UserRead:
    """Обновляет профиль авторизованного пользователя (partial update)."""
    profile = await user_service.update_profile(session, auth_id, data)
    return profile


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удаление профиля текущего пользователя",
)
async def delete_me(
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    user_service: UserService = Depends(get_user_service),
) -> None:
    """Удаляет профиль авторизованного пользователя."""
    await user_service.delete_profile(session, auth_id)
