"""
Сервис бизнес-логики для подбора предложений о работе.

Не содержит HTTP-роуты — только обработчики шины.
Использует репозитории для работы с БД.
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from src.base.service import BaseService
from src.bus.interface import MessageBus
from src.core.bus_topics import BusTopics
from src.modules.job_matcher.models import Subscription
from src.modules.job_matcher.repository import (
    JobOfferRepository,
    SubscriptionRepository,
)

logger = logging.getLogger(__name__)


class JobMatcherService(BaseService[JobOfferRepository]):
    """
    Сервис для подбора предложений.

    Получает job.offer.classified → ищет подходящие подписки.
    """

    def __init__(
        self,
        offer_repo: JobOfferRepository,
        sub_repo: SubscriptionRepository,
        bus: MessageBus,
    ) -> None:
        super().__init__(offer_repo)
        self._sub_repo = sub_repo
        self._bus = bus

    async def handle_start(
        self,
        session: AsyncSession,
        chat_id: int,
    ) -> None:
        """
        Обработка команды /start.

        Проверяет, зарегистрирован ли пользователь.
        Если нет — создаёт учётную запись и профиль.
        """
        from src.core.clients.auth_client import AuthClient
        from src.core.clients.users_client import UsersClient

        auth_client = AuthClient()

        # Проверяем, зарегистрирован ли пользователь в Auth
        existing_auth_id = await auth_client.get_by_identifier(
            identifier=f"tg_{chat_id}",
            session=session,
        )
        if existing_auth_id:
            logger.info("Пользователь уже зарегистрирован: chat_id=%s", chat_id)
            await self._bus.publish(
                BusTopics.BOT_MESSAGE_OUTGOING,
                {
                    "chat_id": chat_id,
                    "text": "Вы уже зарегистрированы! /subscribe — подписаться на предложения",
                },
            )
            return

        users_client = UsersClient()

        auth_id = await auth_client.register(
            identifier=f"tg_{chat_id}",
            identifier_type="telegram",
            session=session,
        )
        await users_client.create_profile(
            auth_id=auth_id,
            session=session,
        )
        logger.info("Пользователь зарегистрирован: auth_id=%s", auth_id)
        await self._bus.publish(
            BusTopics.BOT_MESSAGE_OUTGOING,
            {
                "chat_id": chat_id,
                "text": "Добро пожаловать! Используйте /subscribe для подписки на предложения",
            },
        )

    async def handle_subscribe(
        self,
        session: AsyncSession,
        chat_id: int,
    ) -> None:
        """
        Обработка команды /subscribe.

        Проверяет, зарегистрирован ли пользователь в Auth.
        Если нет — сообщает об ошибке.
        """
        from src.core.clients.auth_client import AuthClient

        auth_client = AuthClient()

        # Проверяем, зарегистрирован ли пользователь в Auth
        existing_auth_id = await auth_client.get_by_identifier(
            identifier=f"tg_{chat_id}",
            session=session,
        )

        if not existing_auth_id:
            logger.warning(
                "Пользователь не зарегистрирован: /subscribe без /start, chat_id=%s",
                chat_id,
            )
            await self._bus.publish(
                BusTopics.BOT_MESSAGE_OUTGOING,
                {
                    "chat_id": chat_id,
                    "text": "Сначала зарегистрируйтесь: /start",
                },
            )
            return

        # Создаём подписку с правильным UUID auth_id
        sub = Subscription(auth_id=existing_auth_id, is_active=True)
        session.add(sub)
        await session.commit()

        logger.info("Подписка создана: auth_id=%s", existing_auth_id)

        await self._bus.publish(
            BusTopics.BOT_MESSAGE_OUTGOING,
            {
                "chat_id": chat_id,
                "text": "Подписка создана! Будем присылать подходящие предложения",
            },
        )

    async def handle_offer_classified(
        self,
        session: AsyncSession,
        title: str,
        tags: list[str] | None = None,
        salary_from: int | None = None,
        salary_to: int | None = None,
        location: str | None = None,
    ) -> None:
        """
        Обработка классифицированного оффера.

        Ищет подходящие подписки и отправляет уведомления.
        """
        matching_subs = await self._sub_repo.find_matching(
            session=session,
            tags=tags,
            salary_min=salary_from,
            salary_max=salary_to,
            location=location,
        )

        logger.info(
            "Оффер %s: найдено %d подходящих подписок",
            title,
            len(matching_subs),
        )

        for sub in matching_subs:
            await self._bus.publish(
                BusTopics.NOTIFICATION_SEND,
                {
                    "auth_id": str(sub.auth_id),
                    "template_name": "job_offer",
                    "channel": "telegram",
                    "body": {
                        "title": title,
                        "tags": tags,
                        "salary_from": salary_from,
                        "salary_to": salary_to,
                        "location": location,
                    },
                },
            )
