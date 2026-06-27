"""
Обработчики событий модуля нотификаций.

Подписка на топик notification.send — основной вход
для отправки уведомлений из других модулей.
"""

import logging
import uuid

import httpx

from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics
from src.core.config import settings

logger = logging.getLogger(__name__)


async def _resolve_email(auth_id: uuid.UUID) -> str | None:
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

        try:
            auth_id = uuid.UUID(auth_id_str)
        except ValueError:
            logger.warning("Некорректный auth_id: %s", auth_id_str)
            return

        # Резолвим email
        email = await _resolve_email(auth_id)
        if not email:
            logger.warning("Email не найден для auth_id=%s", auth_id)
            return

        # Получаем сервис и отправляем
        session, service = await notification_service_factory()
        try:
            await service.send_notification(
                session=session,
                auth_id=auth_id,
                template_name=template_name,
                channel=channel,
                body=body,
                recipient=email,
            )
        except Exception:
            logger.exception(
                "Ошибка отправки уведомления: auth_id=%s, template=%s",
                auth_id,
                template_name,
            )
