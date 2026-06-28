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


async def upload_media_to_storage(
    file_bytes: bytes,
    filename: str,
    content_type: str,
    is_public: bool = False,
) -> str | None:
    """
    Загрузить медиа-файл в storage модуль.

    POST /internal/media/upload
    Возвращает file_id или None при ошибке.
    """
    try:
        async with httpx.AsyncClient() as client:
            # multipart/form-data для UploadFile
            files = {"file": (filename, file_bytes, content_type)}
            data = {"is_public": str(is_public).lower()}

            response = await client.post(
                f"http://localhost:{settings.PORT}/internal/media/",
                files=files,
                data=data,
                timeout=10.0,
            )

            if response.status_code == 201:
                return response.json()["id"]
            else:
                logger.error(
                    "Ошибка загрузки медиа в storage: %d %s",
                    response.status_code,
                    response.text[:200],
                )
    except Exception:
        logger.exception("Ошибка загрузки медиа в storage")
    return None


async def resolve_user_by_auth_id(auth_id: uuid.UUID | str) -> str | None:
    """
    Резолвит email по auth_id через внутренний роут users.

    GET /internal/users/?filters=auth_id+eq+...
    Доступ ограничен network-level.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"http://localhost:{settings.PORT}/internal/users/",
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
