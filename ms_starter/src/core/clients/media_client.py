import logging

from src.core.clients.base import BaseHTTPClient

logger = logging.getLogger(__name__)


class MediaHTTPClient(BaseHTTPClient):
    async def upload_media_to_storage(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        is_public: bool = False,
    ) -> str | None:
        files = {"file": (filename, file_bytes, content_type)}
        data = {"is_public": str(is_public).lower()}

        response = await self.post(
            "/media/",
            files=files,
            data=data,
        )

        if response and response.status_code == 201:
            return response.json()["id"]

        if response:
            logger.error(
                "Ошибка загрузки медиа в storage: %d %s",
                response.status_code,
                response.text[:200],
            )
        return None

    async def get_media_file(self, file_id: str) -> bytes | None:
        response = await self.get(f"/media/{file_id}/download")
        if response and response.status_code == 200:
            return response.content
        return None

    async def delete_media_file(self, file_id: str) -> bool:
        response = await self.delete(f"/media/{file_id}")
        return bool(response and response.status_code == 204)
