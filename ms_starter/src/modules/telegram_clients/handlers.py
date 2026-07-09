"""
Обработчики событий модуля Telegram-клиентов.

Подписка на топик tg.message.send для отправки
сообщений через Telegram-аккаунты.
Подписка на топик tg.message.received для загрузки медиа
и обновления состояния чтения чатов.
"""

import logging
import uuid

from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics
from src.core.clients.media_client import MediaClient
from src.core.database import get_session
from src.modules.telegram_clients.repository import TelegramChatStateRepository

logger = logging.getLogger(__name__)


def register_handlers(bus: MessageBus, client_manager) -> None:
    """
    Регистрация обработчиков событий на шину.

    client_manager передаётся явно, т.к. он не является
    частью DI-контейнера FastAPI.
    """

    @bus.subscribe(BusTopics.TG_MESSAGE_SEND)
    async def handle_send_message(message: dict) -> None:
        """Отправить сообщение через Telegram-аккаунт."""
        account_id_str = message.get("account_id")
        chat_id = message.get("chat_id")
        text = message.get("text", "")

        if not account_id_str or not chat_id or not text:
            logger.warning("Неполные данные для отправки: %s", message)
            return

        account_id = uuid.UUID(account_id_str)
        await client_manager.send_message(account_id, int(chat_id), text)
        logger.info(
            "Сообщение отправлено: account=%s, chat=%s",
            account_id,
            chat_id,
        )

    @bus.subscribe(BusTopics.TG_MESSAGE_RECEIVED)
    async def handle_message_received(message: dict) -> None:
        """
        Обработать входящее сообщение: загрузить медиа и обновить состояние чтения.
        """
        account_id_str = message.get("account_id")
        chat_id = message.get("chat_id")
        message_id = message.get("message_id")

        # Обновляем состояние чтения чата
        if account_id_str and chat_id is not None and message_id is not None:
            try:
                account_id = uuid.UUID(account_id_str)
                async for session in get_session():
                    repository = TelegramChatStateRepository()
                    await repository.upsert_last_read(
                        session=session,
                        account_id=account_id,
                        chat_id=int(chat_id),
                        message_id=int(message_id),
                    )
                    logger.info(
                        "Состояние чтения обновлено: account=%s, chat=%s, message_id=%s",
                        account_id,
                        chat_id,
                        message_id,
                    )
            except Exception:
                logger.exception(
                    "Ошибка обновления состояния чтения: account=%s, chat=%s, message_id=%s",
                    account_id_str,
                    chat_id,
                    message_id,
                )

        # Загрузка медиа
        media_client = MediaClient()
        media_list = message.get("media", [])

        for media_item in media_list:
            temp_data = media_item.get("temp_data")
            if temp_data is None:
                continue

            filename = media_item.get("filename", "unknown.dat")
            content_type = media_item.get("content_type", "application/octet-stream")
            media_type = media_item.get("type", "unknown")
            telegram_id = media_item.get("id", "")

            storage_file_id = await media_client.upload_media_to_storage(
                file_bytes=temp_data,
                filename=filename,
                content_type=content_type,
                is_public=False,
            )

            if storage_file_id:
                media_item["file_id"] = storage_file_id
                logger.info(
                    "Медиа загружено: type=%s, telegram_id=%s, storage_id=%s",
                    media_type,
                    telegram_id,
                    storage_file_id,
                )
            else:
                logger.warning("Не удалось загрузить медиа: %s", filename)

            del media_item["temp_data"]
