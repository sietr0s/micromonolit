"""
Обработчики событий модуля job_matcher.

Подписка на bot.message.incoming — делегирует в JobMatcherService.
Подписка на job.offer.classified — делегирует в JobMatcherService.
"""

import logging

from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics

logger = logging.getLogger(__name__)


def register_start_handlers(
    bus: MessageBus,
    service_factory,
) -> None:
    """
    Регистрация обработчика для команды /start.

    service_factory — async callable, возвращающий (session, JobMatcherService).
    """

    @bus.subscribe(BusTopics.BOT_MESSAGE_INCOMING)
    async def handle_start(message: dict) -> None:
        """Обработчик: /start — регистрация пользователя."""
        chat_id = message.get("chat_id")
        command = message.get("command")

        if command != "/start" or not chat_id:
            return

        session, service = await service_factory()
        await service.handle_start(session=session, chat_id=chat_id)


def register_subscribe_handlers(
    bus: MessageBus,
    service_factory,
) -> None:
    """
    Регистрация обработчика для команды /subscribe.

    service_factory — async callable, возвращающий (session, JobMatcherService).
    """

    @bus.subscribe(BusTopics.BOT_MESSAGE_INCOMING)
    async def handle_subscribe(message: dict) -> None:
        """Обработчик: /subscribe — создание подписки."""
        chat_id = message.get("chat_id")
        command = message.get("command")

        if command != "/subscribe" or not chat_id:
            return

        session, service = await service_factory()
        await service.handle_subscribe(session=session, chat_id=chat_id)


def register_offer_handlers(
    bus: MessageBus,
    service_factory,
) -> None:
    """
    Регистрация обработчика для офферов (job.offer.classified).

    service_factory — async callable, возвращающий (session, JobMatcherService).
    """

    @bus.subscribe(BusTopics.JOB_OFFER_CLASSIFIED)
    async def handle_offer(message: dict) -> None:
        """Обработчик: найти подходящие подписки под оффер."""
        title = message.get("title", "")
        tags = message.get("tags", [])
        salary_from = message.get("salary_from")
        salary_to = message.get("salary_to")
        location = message.get("location")

        if not title:
            logger.warning("Неполные данные оффера: %s", message)
            return

        session, service = await service_factory()
        await service.handle_offer_classified(
            session=session,
            title=title,
            tags=tags,
            salary_from=salary_from,
            salary_to=salary_to,
            location=location,
        )
