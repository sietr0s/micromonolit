"""
Тесты для HTTP-клиента межмодульного взаимодействия.

Используем respx для моков HTTP-запросов.
"""

import json

import pytest
import respx
from httpx import AsyncClient, Response

from src.core.config import settings
from src.modules.telegram_clients.http_client import (
    upload_media_to_storage,
    resolve_user_by_auth_id,
)


@respx.mock
async def test_upload_media_to_storage():
    """POST /internal/media/upload возвращает file_id."""
    file_id = "550e8400-e29b-41d4-a716-446655440000"
    respx.post(f"http://localhost:{settings.PORT}/internal/media/").mock(
        return_value=Response(
            status_code=201,
            json={
                "id": file_id,
                "filename": "photo.jpg",
                "content_type": "image/jpeg",
                "size_bytes": 1024,
                "storage_key": "ab/cd/uuid.jpg",
                "is_public": False,
            }
        )
    )

    result = await upload_media_to_storage(
        b"fake image data",
        filename="photo.jpg",
        content_type="image/jpeg",
        is_public=False,
    )

    assert result == file_id
    assert respx.calls.last.request.method == "POST"


@respx.mock
async def test_resolve_user_by_auth_id_found():
    """GET /internal/users/ находит пользователя."""
    auth_id = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    respx.get(f"http://localhost:{settings.PORT}/internal/users/").mock(
        return_value=Response(
            status_code=200,
            json=[{
                "id": "user-uuid",
                "auth_id": auth_id,
                "email": "user@example.com",
            }]
        )
    )

    email = await resolve_user_by_auth_id(auth_id)
    assert email == "user@example.com"


@respx.mock
async def test_resolve_user_by_auth_id_not_found():
    """GET /internal/users/ не находит пользователя."""
    auth_id = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    respx.get(f"http://localhost:{settings.PORT}/internal/users/").mock(
        return_value=Response(
            status_code=200,
            json=[]
        )
    )

    email = await resolve_user_by_auth_id(auth_id)
    assert email is None
