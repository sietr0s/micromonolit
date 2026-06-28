import logging
import uuid

from src.core.clients.base import BaseHTTPClient

logger = logging.getLogger(__name__)


class UsersHTTPClient(BaseHTTPClient):
    async def resolve_user_by_auth_id(
        self,
        auth_id: uuid.UUID,
    ) -> str | None:
        response = await self.get(
            "/users/",
            params={"filters": f"auth_id+eq+{auth_id}"},
        )

        if response and response.status_code == 200:
            users = response.json()
            if users and len(users) > 0:
                return users[0].get("email")
        return None
