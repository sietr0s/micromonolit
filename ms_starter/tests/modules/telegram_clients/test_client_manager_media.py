"""
Тесты для загрузки медиа в storage при получении сообщений.

Используем respx для моков HTTP-запросов к storage API.
"""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import respx
from httpx import Response

from src.bus.in_memory.producer import InMemoryProducer
from src.core.bus_topics import BusTopics
from src.modules.telegram_clients.client_manager import TelegramClientManager


@pytest.mark.asyncio
@respx.mock
async def test_on_new_message_with_photo_uploads_to_storage():
    """Входящее сообщение с фото загружается в storage."""
    storage_file_id = "550e8400-e29b-41d4-a716-446655440000"
    telegram_media_id = "AQADBAAT..."

    # Mock storage API
    respx.post("http://localhost:8000/internal/media/").mock(
        return_value=Response(
            status_code=201,
            json={
                "id": storage_file_id,
                "filename": f"{telegram_media_id}.dat",
                "content_type": "image/jpeg",
                "size_bytes": 1024,
                "is_public": False,
            }
        )
    )

    # Mock MessageBus
    published_messages = []

    class MockBus:
        async def publish(self, topic, message):
            published_messages.append((topic, message))

    # Mock Telethon client с правильным .on() декоратором
    mock_client = MagicMock()
    registered_handlers = []

    def mock_on(event_type):
        def decorator(func):
            registered_handlers.append(func)
            return func
        return decorator

    mock_client.on = mock_on
    
    # Mock download_media — возвращает bytes
    async def mock_download_media(media, bytes=True):
        return b"fake image data"
    
    mock_client.download_media = mock_download_media

    # Создаём менеджер с моком шины
    manager = TelegramClientManager(MockBus())
    account_id = uuid.UUID("12345678-1234-5678-1234-567812345678")
    manager._clients[account_id] = mock_client

    # Регистрируем handler
    manager._register_message_handler(account_id, mock_client)

    # Mock Telethon event
    mock_event = MagicMock()
    mock_event.chat_id = -1001234567890
    mock_event.sender_id = 123456789
    
    # Mock message
    mock_message = MagicMock()
    mock_message.id = 42
    mock_message.text = "Привет с фото!"
    mock_message.media = MagicMock()
    mock_message.media.id = telegram_media_id
    mock_message.media.__class__.__name__ = "MessageMediaPhoto"
    
    mock_event.message = mock_message

    # Вызываем зарегистрированный handler
    assert len(registered_handlers) == 1
    await registered_handlers[0](mock_event)

    # Проверяем что сообщение было опубликовано
    assert len(published_messages) == 1
    topic, message = published_messages[0]
    
    assert topic == BusTopics.TG_MESSAGE_RECEIVED
    assert message["account_id"] == str(account_id)
    assert message["chat_id"] == -1001234567890
    assert message["message_id"] == 42
    assert message["text"] == "Привет с фото!"
    assert len(message["media"]) == 1
    assert message["media"][0]["type"] == "messagemediaphoto"
    assert message["media"][0]["id"] == telegram_media_id
    assert message["media"][0]["file_id"] == storage_file_id


@pytest.mark.asyncio
@respx.mock
async def test_on_new_message_with_media_upload_error():
    """Входящее сообщение с медиа при ошибке загрузки имеет file_id=None."""
    # Mock storage API — ошибка 500
    respx.post("http://localhost:8000/internal/media/").mock(
        return_value=Response(status_code=500, text="Internal Server Error")
    )

    # Mock MessageBus
    published_messages = []

    class MockBus:
        async def publish(self, topic, message):
            published_messages.append((topic, message))

    # Mock Telethon client
    mock_client = MagicMock()
    registered_handlers = []

    def mock_on(event_type):
        def decorator(func):
            registered_handlers.append(func)
            return func
        return decorator

    mock_client.on = mock_on
    
    async def mock_download_media(media, bytes=True):
        return b"fake image data"
    
    mock_client.download_media = mock_download_media

    manager = TelegramClientManager(MockBus())
    account_id = uuid.UUID("12345678-1234-5678-1234-567812345678")
    manager._clients[account_id] = mock_client

    manager._register_message_handler(account_id, mock_client)

    # Mock event
    mock_event = MagicMock()
    mock_event.chat_id = -1001234567890
    mock_event.sender_id = 123456789
    
    mock_message = MagicMock()
    mock_message.id = 42
    mock_message.text = "Сообщение с медиа"
    mock_message.media = MagicMock()
    mock_message.media.id = "media123"
    mock_message.media.__class__.__name__ = "MessageMediaDocument"
    
    mock_event.message = mock_message

    assert len(registered_handlers) == 1
    await registered_handlers[0](mock_event)

    # Проверяем что сообщение опубликовано с file_id=None
    assert len(published_messages) == 1
    topic, message = published_messages[0]
    
    assert topic == BusTopics.TG_MESSAGE_RECEIVED
    assert len(message["media"]) == 1
    assert message["media"][0]["file_id"] is None
    assert message["media"][0]["id"] == "media123"


@pytest.mark.asyncio
async def test_on_new_message_without_media():
    """Входящее сообщение без медиа не загружает ничего в storage."""
    published_messages = []

    class MockBus:
        async def publish(self, topic, message):
            published_messages.append((topic, message))

    mock_client = MagicMock()
    registered_handlers = []

    def mock_on(event_type):
        def decorator(func):
            registered_handlers.append(func)
            return func
        return decorator

    mock_client.on = mock_on
    
    # download_media не должен вызываться
    mock_client.download_media = AsyncMock(return_value=b"should not be called")

    manager = TelegramClientManager(MockBus())
    account_id = uuid.UUID("12345678-1234-5678-1234-567812345678")
    manager._clients[account_id] = mock_client

    manager._register_message_handler(account_id, mock_client)

    mock_event = MagicMock()
    mock_event.chat_id = -1001234567890
    mock_event.sender_id = 123456789
    
    mock_message = MagicMock()
    mock_message.id = 42
    mock_message.text = "Текстовое сообщение"
    mock_message.media = None  # Нет медиа
    
    mock_event.message = mock_message

    assert len(registered_handlers) == 1
    await registered_handlers[0](mock_event)

    assert len(published_messages) == 1
    topic, message = published_messages[0]
    
    assert topic == BusTopics.TG_MESSAGE_RECEIVED
    assert message["text"] == "Текстовое сообщение"
    assert message["media"] == []
    # download_media не должен был вызываться
    mock_client.download_media.assert_not_called()


@pytest.mark.asyncio
@respx.mock
async def test_on_new_message_with_video_uploads_to_storage():
    """Входящее сообщение с видео загружается в storage."""
    storage_file_id = "660e8400-e29b-41d4-a716-446655440001"
    telegram_media_id = "video123"

    respx.post("http://localhost:8000/internal/media/").mock(
        return_value=Response(
            status_code=201,
            json={
                "id": storage_file_id,
                "filename": f"{telegram_media_id}.dat",
                "content_type": "video/mp4",
                "size_bytes": 2048,
                "is_public": False,
            }
        )
    )

    published_messages = []

    class MockBus:
        async def publish(self, topic, message):
            published_messages.append((topic, message))

    mock_client = MagicMock()
    registered_handlers = []

    def mock_on(event_type):
        def decorator(func):
            registered_handlers.append(func)
            return func
        return decorator

    mock_client.on = mock_on
    
    async def mock_download_media(media, bytes=True):
        return b"fake video data"
    
    mock_client.download_media = mock_download_media

    manager = TelegramClientManager(MockBus())
    account_id = uuid.UUID("12345678-1234-5678-1234-567812345678")
    manager._clients[account_id] = mock_client

    manager._register_message_handler(account_id, mock_client)

    mock_event = MagicMock()
    mock_event.chat_id = -1001234567890
    mock_event.sender_id = 123456789
    
    mock_message = MagicMock()
    mock_message.id = 43
    mock_message.text = "Видео"
    mock_message.media = MagicMock()
    mock_message.media.id = telegram_media_id
    mock_message.media.__class__.__name__ = "MessageMediaDocument"
    
    mock_event.message = mock_message

    assert len(registered_handlers) == 1
    await registered_handlers[0](mock_event)

    assert len(published_messages) == 1
    topic, message = published_messages[0]
    
    assert topic == BusTopics.TG_MESSAGE_RECEIVED
    assert len(message["media"]) == 1
    assert message["media"][0]["type"] == "messagemediadocument"
    assert message["media"][0]["id"] == telegram_media_id
    assert message["media"][0]["file_id"] == storage_file_id
