"""
HTTP-клиент для межмодульного взаимодействия.

Вызовы к другим модулям через internal API (httpx).
Не импортировать сервисы других модулей напрямую!
"""

import logging
import uuid

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)


async def resolve_user_by_auth_id(auth_id: uuid.UUID) -> str | None:
    """
    Резолвит email по auth_id через внутренний роут users.

    GET /internal/users/?filters=auth_id+eq+...
    Доступ ограничен network-level.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.INTERNAL_API_BASE_URL}/users/",
                params={"filters": f"auth_id+eq+{auth_id}"},
                timeout=5.0,
            )
            if response.status_code == 200:
                users = response.json()
                if users and len(users) > 0:
                    return users[0].get("email")
    except Exception:
        logger.exception("Ошибка резолва email для auth_id=%s", auth_id)
    return None
