import pytest
import respx
from httpx import Response

from src.core.clients.users_client import UsersHTTPClient


@respx.mock
@pytest.mark.asyncio
async def test_resolve_user_by_auth_id_found():
    auth_id = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    respx.get("http://localhost:8000/internal/users/").mock(
        return_value=Response(
            200,
            json=[{
                "id": "user-uuid",
                "auth_id": auth_id,
                "email": "user@example.com",
            }]
        )
    )

    client = UsersHTTPClient()
    email = await client.resolve_user_by_auth_id(auth_id)
    assert email == "user@example.com"


@respx.mock
@pytest.mark.asyncio
async def test_resolve_user_by_auth_id_not_found():
    auth_id = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    respx.get("http://localhost:8000/internal/users/").mock(
        return_value=Response(200, json=[])
    )

    client = UsersHTTPClient()
    email = await client.resolve_user_by_auth_id(auth_id)
    assert email is None
