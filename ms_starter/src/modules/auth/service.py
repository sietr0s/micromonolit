"""
Сервис авторизации.

Содержит бизнес-логику регистрации и входа.
Модуль auth полностью изолирован — он не создаёт профиль
пользователя и не зависит от модуля users.
Профиль создаётся отдельным запросом через роут /users/.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from src.base.service import BaseService
from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics
from src.core.exceptions import ConflictError, UnauthorizedError
from src.core.security import create_access_token, hash_password, verify_password
from src.modules.auth.repository import AuthRepository
from src.modules.auth.schemas.api import LoginRequest, RegisterRequest, TokenResponse
from src.modules.auth.schemas.events import UserLoggedIn, UserRegistered


class AuthService(BaseService[AuthRepository]):
    """
    Сервис авторизации: регистрация и вход.

    При регистрации:
    1. Проверяет уникальность email
    2. Хэширует пароль
    3. Создаёт AuthAccount
    4. Публикует событие UserRegistered

    При входе:
    1. Ищет учётную запись по email
    2. Проверяет пароль
    3. Генерирует JWT-токен
    4. Публикует событие UserLoggedIn
    """

    def __init__(self, repository: AuthRepository, message_bus: MessageBus) -> None:
        super().__init__(repository)
        self.message_bus = message_bus

    async def register(
        self,
        session: AsyncSession,
        data: RegisterRequest,
    ) -> TokenResponse:
        """
        Регистрация нового пользователя.

        Создаёт только учётную запись авторизации.
        Профиль пользователя создаётся отдельным запросом
        через POST /users/ с auth_id из JWT.
        """
        # Проверяем уникальность email
        existing = await self.repository.get_by_email(session, data.email)
        if existing:
            raise ConflictError(detail="Пользователь с таким email уже существует")

        # Хэшируем пароль и создаём учётную запись
        hashed_pw = hash_password(data.password)
        account = await self.repository.create(session, {
            "email": data.email,
            "hashed_password": hashed_pw,
        })

        # Публикуем событие о регистрации
        event = UserRegistered(auth_id=account.id, email=account.email)
        await self.message_bus.publish(BusTopics.USER_REGISTERED, event.to_bus_dict())

        # Генерируем токен для автоматического входа после регистрации
        token = create_access_token(str(account.id), account.role)
        return TokenResponse(access_token=token)

    async def login(
        self,
        session: AsyncSession,
        data: LoginRequest,
    ) -> TokenResponse:
        """Авторизация пользователя: проверяет email/пароль и возвращает JWT."""
        account = await self.repository.get_by_email(session, data.email)
        if not account:
            raise UnauthorizedError(detail="Неверный email или пароль")

        if not verify_password(data.password, account.hashed_password):
            raise UnauthorizedError(detail="Неверный email или пароль")

        # Публикуем событие о входе
        event = UserLoggedIn(auth_id=account.id, email=account.email)
        await self.message_bus.publish(BusTopics.USER_LOGGED_IN, event.to_bus_dict())

        token = create_access_token(str(account.id), account.role)
        return TokenResponse(access_token=token)
