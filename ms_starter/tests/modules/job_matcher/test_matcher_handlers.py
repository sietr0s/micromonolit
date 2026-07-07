"""
Тесты обработчиков модуля job_matcher.

Проверяют, что handlers правильно делегируют в JobMatcherService.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.bus.in_memory.producer import InMemoryProducer
from src.core.bus_topics import BusTopics
from src.modules.job_matcher.handlers import (
    register_start_handlers,
    register_subscribe_handlers,
    register_offer_handlers,
)
from src.modules.job_matcher.models import Subscription, JobOffer
from src.modules.job_matcher.repository import (
    JobOfferRepository,
    SubscriptionRepository,
)
from src.modules.job_matcher.service import JobMatcherService
from tests.conftest import MockBus


class TestHandlers:
    """Тесты обработчиков шины."""

    async def test_start_handler_registers(self):
        """
        register_start_handlers не падает.
        """
        bus = InMemoryProducer()
        service = JobMatcherService(
            offer_repo=JobOfferRepository(model=JobOffer),
            sub_repo=SubscriptionRepository(model=Subscription),
            bus=MockBus(),
        )

        async def service_factory():
            return None, service

        # Не должно быть ошибки
        register_start_handlers(bus=bus, service_factory=service_factory)

    async def test_subscribe_handler_registers(self):
        """
        register_subscribe_handlers не падает.
        """
        bus = InMemoryProducer()
        service = JobMatcherService(
            offer_repo=JobOfferRepository(model=JobOffer),
            sub_repo=SubscriptionRepository(model=Subscription),
            bus=MockBus(),
        )

        async def service_factory():
            return None, service

        register_subscribe_handlers(bus=bus, service_factory=service_factory)

    async def test_offer_handler_registers(self):
        """
        register_offer_handlers не падает.
        """
        bus = InMemoryProducer()
        service = JobMatcherService(
            offer_repo=JobOfferRepository(model=JobOffer),
            sub_repo=SubscriptionRepository(model=Subscription),
            bus=MockBus(),
        )

        async def service_factory():
            return None, service

        register_offer_handlers(bus=bus, service_factory=service_factory)