"""Публичные схемы модуля auth."""

from .auth import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)

__all__ = [
    "RegisterRequest",
    "LoginRequest",
    "TokenResponse",
    "ChangePasswordRequest",
    "DeleteAccountRequest",
]
