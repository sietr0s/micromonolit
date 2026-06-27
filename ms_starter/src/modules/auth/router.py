"""
Роутер модуля авторизации.

Определяет HTTP-эндпоинты для регистрации и входа.
Модуль auth полностью изолирован — не зависит от модуля users.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_auth_service, get_db_session
from src.modules.auth.schemas.api import LoginRequest, RegisterRequest, TokenResponse
from src.modules.auth.service import AuthService

router = APIRouter()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация нового пользователя",
)
async def register(
    data: RegisterRequest,
    session: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """
    Регистрация: создаёт учётную запись авторизации и возвращает JWT.

    Профиль пользователя создаётся отдельным запросом POST /users/.
    """
    return await auth_service.register(session, data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Авторизация пользователя",
)
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Авторизация: проверяет email/пароль и возвращает JWT-токен."""
    return await auth_service.login(session, data)
