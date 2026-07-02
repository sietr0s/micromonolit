"""
Обработчики событий модуля нотификаций.

Подписка на топик notification.send — основной вход
для отправки уведомлений из других модулей.
"""

import logging
import uuid

from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics

logger = logging.getLogger(__name__)


async def _resolve_email(auth_id: uuid.UUID) -> str | None:
    """
    Резолвит email по auth_id через новый клиент UsersClient.
    """
    from src.core.clients import UsersClient

    client = UsersClient()
    return await client.resolve_email_by_auth_id(auth_id)


def register_handlers(
    bus: MessageBus, notification_service_factory
) -> None:
    """
    Регистрация обработчиков событий на шину.

    notification_service_factory — async callable, возвращающий
    кортеж (session, NotificationService).
    """

    @bus.subscribe(BusTopics.NOTIFICATION_SEND)
    async def handle_notification_send(message: dict) -> None:
        """Обработчик: отправить уведомление."""
        auth_id_str = message.get("auth_id")
        template_name = message.get("template_name")
        channel = message.get("channel", "email")
        body = message.get("body", {})

        if not auth_id_str or not template_name:
            logger.warning("Неполные данные для уведомления: %s", message)
            return

        auth_id = uuid.UUID(auth_id_str)

        # Резолвим email
        email = await _resolve_email(auth_id)
        if not email:
            logger.warning("Email не найден для auth_id=%s", auth_id)
            return

        # Получаем сервис и отправляем
        session, service = await notification_service_factory()
        await service.send_notification(
            session=session,
            auth_id=auth_id,
            template_name=template_name,
            channel=channel,
            body=body,
            recipient=email,
        )
