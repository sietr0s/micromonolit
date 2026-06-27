"""
Роутер модуля Telegram-клиентов.

Определяет HTTP-эндпоинты для авторизации и управления
Telegram-аккаунтами. auth_id извлекается из JWT-токена.
"""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_current_user, get_db_session, get_telegram_client_service
from src.modules.telegram_clients.schemas.api import (
    AccountRead,
    AuthStep1Response,
    AuthStep2Response,
    AuthStep3Response,
    ChatRead,
    CodeRequest,
    MessageRead,
    PasswordRequest,
    PhoneRequest,
)
from src.modules.telegram_clients.service import TelegramClientService

router = APIRouter()


# --- Авторизация ---


@router.post(
    "/auth/phone",
    response_model=AuthStep1Response,
    summary="Шаг 1: отправить номер телефона",
)
async def auth_phone(
    data: PhoneRequest,
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    service: TelegramClientService = Depends(get_telegram_client_service),
) -> AuthStep1Response:
    """Отправляет SMS-код на указанный номер телефона."""
    return await service.request_code(session, data, auth_id)


@router.post(
    "/auth/code",
    response_model=AuthStep2Response,
    summary="Шаг 2: ввести SMS-код",
)
async def auth_code(
    data: CodeRequest,
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    service: TelegramClientService = Depends(get_telegram_client_service),
) -> AuthStep2Response:
    """Вводит SMS-код. Если аккаунт с 2FA — возвращает статус 2fa_required."""
    return await service.verify_code(session, data, auth_id)


@router.post(
    "/auth/password",
    response_model=AuthStep3Response,
    summary="Шаг 3: ввести пароль 2FA",
)
async def auth_password(
    data: PasswordRequest,
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    service: TelegramClientService = Depends(get_telegram_client_service),
) -> AuthStep3Response:
    """Вводит пароль облачного шифрования (2FA)."""
    return await service.verify_password(session, data, auth_id)


# --- Управление аккаунтами ---


@router.get(
    "/",
    response_model=list[AccountRead],
    summary="Список Telegram-аккаунтов",
)
async def get_accounts(
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    service: TelegramClientService = Depends(get_telegram_client_service),
) -> list[AccountRead]:
    """Возвращает все Telegram-аккаунты текущего пользователя."""
    return await service.get_accounts(session, auth_id)


@router.delete(
    "/{account_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить Telegram-аккаунт",
)
async def delete_account(
    account_id: uuid.UUID,
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    service: TelegramClientService = Depends(get_telegram_client_service),
) -> None:
    """Удаляет Telegram-аккаунт, отключает клиент, удаляет сессию."""
    await service.delete_account(session, account_id, auth_id)


# --- Чаты и сообщения ---


@router.get(
    "/{account_id}/chats",
    response_model=list[ChatRead],
    summary="Список чатов аккаунта",
)
async def get_chats(
    account_id: uuid.UUID,
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    service: TelegramClientService = Depends(get_telegram_client_service),
) -> list[ChatRead]:
    """Возвращает все чаты указанного Telegram-аккаунта."""
    return await service.get_chats(session, account_id, auth_id)


@router.get(
    "/{account_id}/chats/{chat_id}/messages",
    response_model=list[MessageRead],
    summary="Сообщения чата",
)
async def get_messages(
    account_id: uuid.UUID,
    chat_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    auth_id: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    service: TelegramClientService = Depends(get_telegram_client_service),
) -> list[MessageRead]:
    """Возвращает сообщения указанного чата (on-demand из Telegram API)."""
    return await service.get_messages(session, account_id, chat_id, auth_id, limit)
