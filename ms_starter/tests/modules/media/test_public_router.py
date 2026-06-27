"""Интеграционные тесты публичных роутов /media/."""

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


@pytest_asyncio.fixture
async def auth_headers(auth_token_for_account):
    return {"Authorization": f"Bearer {auth_token_for_account}"}


class TestPublicUpload:
    @pytest.mark.asyncio
    async def test_upload_requires_auth(self, client: AsyncClient):
        file_data = io.BytesIO(b"test content")
        resp = await client.post(
            "/media/upload",
            files={"file": ("test.txt", file_data, "text/plain")},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_upload_success(self, client: AsyncClient, auth_headers):
        file_data = io.BytesIO(b"hello world")
        resp = await client.post(
            "/media/upload",
            files={"file": ("test.txt", file_data, "text/plain")},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["filename"] == "test.txt"
        assert body["content_type"] == "text/plain"
        assert body["is_public"] is False

    @pytest.mark.asyncio
    async def test_upload_public_file(self, client: AsyncClient, auth_headers):
        file_data = io.BytesIO(b"public content")
        resp = await client.post(
            "/media/upload",
            files={"file": ("pub.txt", file_data, "text/plain")},
            data={"is_public": "true"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["is_public"] is True


class TestPublicGet:
    @pytest.mark.asyncio
    async def test_get_public_file(self, client: AsyncClient, auth_headers):
        file_data = io.BytesIO(b"public data")
        upload_resp = await client.post(
            "/media/upload",
            files={"file": ("pub.txt", file_data, "text/plain")},
            data={"is_public": "true"},
            headers=auth_headers,
        )
        file_id = upload_resp.json()["id"]

        resp = await client.get(f"/media/{file_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == file_id

    @pytest.mark.asyncio
    async def test_get_private_file_returns_404(self, client: AsyncClient, auth_headers):
        file_data = io.BytesIO(b"private data")
        upload_resp = await client.post(
            "/media/upload",
            files={"file": ("priv.txt", file_data, "text/plain")},
            headers=auth_headers,
        )
        file_id = upload_resp.json()["id"]

        resp = await client.get(f"/media/{file_id}")
        assert resp.status_code == 404


class TestPublicDownload:
    @pytest.mark.asyncio
    async def test_download_public_file(self, client: AsyncClient, auth_headers):
        file_data = io.BytesIO(b"download me")
        upload_resp = await client.post(
            "/media/upload",
            files={"file": ("dl.txt", file_data, "text/plain")},
            data={"is_public": "true"},
            headers=auth_headers,
        )
        file_id = upload_resp.json()["id"]

        resp = await client.get(f"/media/{file_id}/download")
        assert resp.status_code == 200
        assert resp.content == b"download me"

    @pytest.mark.asyncio
    async def test_download_private_file_returns_404(self, client: AsyncClient, auth_headers):
        file_data = io.BytesIO(b"private")
        upload_resp = await client.post(
            "/media/upload",
            files={"file": ("priv.txt", file_data, "text/plain")},
            headers=auth_headers,
        )
        file_id = upload_resp.json()["id"]

        resp = await client.get(f"/media/{file_id}/download")
        assert resp.status_code == 404


class TestPublicDelete:
    @pytest.mark.asyncio
    async def test_delete_requires_auth(self, client: AsyncClient):
        resp = await client.delete("/media/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_delete_success(self, client: AsyncClient, auth_headers):
        file_data = io.BytesIO(b"to delete")
        upload_resp = await client.post(
            "/media/upload",
            files={"file": ("del.txt", file_data, "text/plain")},
            headers=auth_headers,
        )
        file_id = upload_resp.json()["id"]

        resp = await client.delete(f"/media/{file_id}", headers=auth_headers)
        assert resp.status_code == 204
