"""
Тесты модуля авторизации: сервис и репозиторий.
"""


import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, UnauthorizedError
from src.modules.auth.repository import AuthRepository
from src.modules.auth.schemas.api import LoginRequest, RegisterRequest
from src.modules.auth.service import AuthService


class TestAuthRepository:
    """Тесты репозитория авторизации."""

    async def test_get_by_email_found(
        self, db_session: AsyncSession, auth_repository: AuthRepository
    ):
        """Поиск существующего email."""
        await auth_repository.create(db_session, {
            "email": "find@test.com",
            "hashed_password": "hashed",
        })
        found = await auth_repository.get_by_email(db_session, "find@test.com")
        assert found is not None
        assert found.email == "find@test.com"

    async def test_get_by_email_not_found(
        self, db_session: AsyncSession, auth_repository: AuthRepository
    ):
        """Поиск несуществующего email возвращает None."""
        found = await auth_repository.get_by_email(db_session, "missing@test.com")
        assert found is None


class TestAuthService:
    """Тесты сервиса авторизации."""

    async def test_register_success(
        self, db_session: AsyncSession, auth_service: AuthService
    ):
        """Успешная регистрация возвращает JWT-токен."""
        data = RegisterRequest(email="new@test.com", password="securepass123")
        result = await auth_service.register(db_session, data)
        assert result.access_token is not None
        assert result.token_type == "bearer"

    async def test_register_duplicate_email(
        self, db_session: AsyncSession, auth_service: AuthService
    ):
        """Повторная регистрация с тем же email вызывает ConflictError."""
        data = RegisterRequest(email="dup@test.com", password="securepass123")
        await auth_service.register(db_session, data)

        with pytest.raises(ConflictError):
            await auth_service.register(db_session, data)

    async def test_register_publishes_event(
        self, db_session: AsyncSession, auth_service: AuthService
    ):
        """При регистрации публикуется событие user.registered."""
        published = []

        class MockBus:
            async def publish(self, topic, message):
                published.append((topic, message))

        service = AuthService(repository=AuthRepository(), message_bus=MockBus())
        data = RegisterRequest(email="event@test.com", password="securepass123")
        await service.register(db_session, data)

        assert len(published) == 1
        assert published[0][0] == "user.registered"
        assert published[0][1]["email"] == "event@test.com"

    async def test_login_success(
        self, db_session: AsyncSession, auth_service: AuthService
    ):
        """Успешный вход возвращает JWT-токен."""
        # Сначала регистрируемся
        reg_data = RegisterRequest(email="login@test.com", password="securepass123")
        await auth_service.register(db_session, reg_data)

        # Затем входим
        login_data = LoginRequest(email="login@test.com", password="securepass123")
        result = await auth_service.login(db_session, login_data)
        assert result.access_token is not None

    async def test_login_wrong_email(
        self, db_session: AsyncSession, auth_service: AuthService
    ):
        """Вход с несуществующим email вызывает UnauthorizedError."""
        login_data = LoginRequest(email="nobody@test.com", password="securepass123")
        with pytest.raises(UnauthorizedError):
            await auth_service.login(db_session, login_data)

    async def test_login_wrong_password(
        self, db_session: AsyncSession, auth_service: AuthService
    ):
        """Вход с неверным паролем вызывает UnauthorizedError."""
        reg_data = RegisterRequest(email="wrongpw@test.com", password="securepass123")
        await auth_service.register(db_session, reg_data)

        login_data = LoginRequest(email="wrongpw@test.com", password="wrongpassword")
        with pytest.raises(UnauthorizedError):
            await auth_service.login(db_session, login_data)

    async def test_login_publishes_event(
        self, db_session: AsyncSession, auth_service: AuthService
    ):
        """При входе публикуется событие user.logged_in."""
        published = []

        class MockBus:
            async def publish(self, topic, message):
                published.append((topic, message))

        service = AuthService(repository=AuthRepository(), message_bus=MockBus())

        # Регистрация
        reg_data = RegisterRequest(email="logevent@test.com", password="securepass123")
        await service.register(db_session, reg_data)

        # Вход
        login_data = LoginRequest(email="logevent@test.com", password="securepass123")
        await service.login(db_session, login_data)

        # Второе событие — user.logged_in
        assert published[1][0] == "user.logged_in"
        assert published[1][1]["email"] == "logevent@test.com"
