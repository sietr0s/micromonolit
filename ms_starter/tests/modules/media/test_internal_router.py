"""Интеграционные тесты internal-роутов /internal/media/."""

import io

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from src.core.dependencies import get_db_session
from src.main import app
from tests.conftest import TestSessionLocal


async def _override_get_db_session():
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db_session] = _override_get_db_session


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


class TestInternalUpload:
    @pytest.mark.asyncio
    async def test_upload_without_auth(self, client: AsyncClient):
        file_data = io.BytesIO(b"internal upload")
        resp = await client.post(
            "/internal/media/upload",
            files={"file": ("int.txt", file_data, "text/plain")},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["filename"] == "int.txt"
        assert body["is_public"] is False


class TestInternalGet:
    @pytest.mark.asyncio
    async def test_get_any_file(self, client: AsyncClient):
        file_data = io.BytesIO(b"internal get")
        upload_resp = await client.post(
            "/internal/media/upload",
            files={"file": ("get.txt", file_data, "text/plain")},
        )
        file_id = upload_resp.json()["id"]

        resp = await client.get(f"/internal/media/{file_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == file_id

    @pytest.mark.asyncio
    async def test_get_private_file(self, client: AsyncClient):
        file_data = io.BytesIO(b"private internal")
        upload_resp = await client.post(
            "/internal/media/upload",
            files={"file": ("priv.txt", file_data, "text/plain")},
        )
        file_id = upload_resp.json()["id"]

        # Internal-роут отдаёт приватные файлы
        resp = await client.get(f"/internal/media/{file_id}")
        assert resp.status_code == 200


class TestInternalDownload:
    @pytest.mark.asyncio
    async def test_download_any_file(self, client: AsyncClient):
        file_data = io.BytesIO(b"download internal")
        upload_resp = await client.post(
            "/internal/media/upload",
            files={"file": ("dl.txt", file_data, "text/plain")},
        )
        file_id = upload_resp.json()["id"]

        resp = await client.get(f"/internal/media/{file_id}/download")
        assert resp.status_code == 200
        assert resp.content == b"download internal"


class TestInternalDelete:
    @pytest.mark.asyncio
    async def test_delete_without_auth(self, client: AsyncClient):
        file_data = io.BytesIO(b"to delete internal")
        upload_resp = await client.post(
            "/internal/media/upload",
            files={"file": ("del.txt", file_data, "text/plain")},
        )
        file_id = upload_resp.json()["id"]

        resp = await client.delete(f"/internal/media/{file_id}")
        assert resp.status_code == 204

        # Файл удалён
        resp = await client.get(f"/internal/media/{file_id}")
        assert resp.status_code == 404
