import pytest
import respx
from httpx import Response

from src.core.clients.media_client import MediaHTTPClient


@respx.mock
@pytest.mark.asyncio
async def test_upload_media_to_storage_success():
    file_id = "550e8400-e29b-41d4-a716-446655440000"
    respx.post("http://localhost:8000/internal/media/").mock(
        return_value=Response(
            201,
            json={
                "id": file_id,
                "filename": "photo.jpg",
                "content_type": "image/jpeg",
                "size_bytes": 1024,
            }
        )
    )

    client = MediaHTTPClient()
    result = await client.upload_media_to_storage(
        b"fake image data",
        filename="photo.jpg",
        content_type="image/jpeg",
    )
    assert result == file_id


@respx.mock
@pytest.mark.asyncio
async def test_get_media_file_success():
    respx.get("http://localhost:8000/internal/media/550e8400/download").mock(
        return_value=Response(200, content=b"file content")
    )

    client = MediaHTTPClient()
    content = await client.get_media_file("550e8400")
    assert content == b"file content"


@respx.mock
@pytest.mark.asyncio
async def test_delete_media_file_success():
    respx.delete("http://localhost:8000/internal/media/550e8400").mock(
        return_value=Response(204)
    )

    client = MediaHTTPClient()
    result = await client.delete_media_file("550e8400")
    assert result is True
