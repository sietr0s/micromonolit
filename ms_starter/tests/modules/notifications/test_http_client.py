
import httpx
import respx

from src.core.config import settings
from src.modules.notifications.http_client import resolve_user_by_auth_id


@respx.mock
async def test_resolve_user_by_auth_id_found():
    auth_id = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    respx.get(f"{settings.INTERNAL_API_BASE_URL}/users/").mock(
        return_value=httpx.Response(
            200,
            json=[{"id": "user-uuid", "auth_id": auth_id, "email": "user@example.com"}]
        )
    )
    email = await resolve_user_by_auth_id(auth_id)
    assert email == "user@example.com"


@respx.mock
async def test_resolve_user_by_auth_id_not_found():
    auth_id = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    respx.get(f"{settings.INTERNAL_API_BASE_URL}/users/").mock(
        return_value=httpx.Response(200, json=[])
    )
    email = await resolve_user_by_auth_id(auth_id)
    assert email is None
