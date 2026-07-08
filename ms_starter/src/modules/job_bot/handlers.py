"""
Обработчики событий модуля job_bot (шлюз Telegram).

Подписка на bot.message.incoming — входящие сообщения от пользователя.
Подписка на bot.message.outgoing — исходящие сообщения пользователю.
Никакой бизнес-логики — только транспорт.
"""

import logging

from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics
from src.modules.job_bot.service import BotService

logger = logging.getLogger(__name__)


def register_outgoing_handlers(bus: MessageBus, bot_service: BotService) -> None:
    """
    Регистрация обработчиков исходящих сообщений.

    bot_service — экземпляр BotService для отправки сообщений.
    """

    @bus.subscribe(BusTopics.BOT_MESSAGE_OUTGOING)
    async def handle_outgoing_message(message: dict) -> None:
        """Обработчик: отправить сообщение пользователю через Telegram-бота."""
        chat_id = message.get("chat_id")
        text = message.get("text", "")
        keyboard = message.get("keyboard")

        if not chat_id or not text:
            logger.warning("Неполные данные для отправки: %s", message)
            return

        await bot_service.send_message(
            chat_id=int(chat_id),
            text=text,
            keyboard=keyboard,
        )


def register_incoming_handlers(bus: MessageBus) -> None:
    """
    Регистрация обработчиков входящих сообщений.

    Публикует bot.message.incoming — job_matcher подписывается
    и обрабатывает бизнес-логику.
    """

    @bus.subscribe(BusTopics.BOT_MESSAGE_INCOMING)
    async def handle_incoming_message(message: dict) -> None:
        """Обработчик: входящее сообщение от пользователя."""
        chat_id = message.get("chat_id")
        text = message.get("text", "")
        command = message.get("command")

        if not chat_id:
            logger.warning("Нет chat_id во входящем сообщении: %s", message)
            return

        if command == "/start":
            logger.info("Команда /start от chat_id=%s", chat_id)
            # ✅ Публикуем исходящее сообщение с приветствием
            await bus.publish(
                BusTopics.BOT_MESSAGE_OUTGOING,
                {
                    "chat_id": chat_id,
                    "text": "Добро пожаловать! Я бот для поиска вакансий.",
                },
            )
