import logging
from typing import Any

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)


class BaseHTTPClient:
    def __init__(self, base_url: str | None = None, timeout: float = 10.0) -> None:
        self._base_url = base_url or settings.INTERNAL_API_BASE_URL
        self._timeout = timeout

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> httpx.Response | None:
        try:
            async with httpx.AsyncClient() as client:
                url = f"{self._base_url}{path}"
                response = await client.request(
                    method,
                    url,
                    timeout=self._timeout,
                    **kwargs,
                )
                return response
        except Exception:
            logger.exception("Ошибка HTTP-запроса: %s %s", method, path)
        return None

    async def get(self, path: str, **kwargs: Any) -> httpx.Response | None:
        return await self._request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs: Any) -> httpx.Response | None:
        return await self._request("POST", path, **kwargs)

    async def delete(self, path: str, **kwargs: Any) -> httpx.Response | None:
        return await self._request("DELETE", path, **kwargs)
