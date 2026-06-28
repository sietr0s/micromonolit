"""
Сервис модуля нотификаций.

Управляет шаблонами, историей и отправкой уведомлений.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.base.service import BaseService
from src.core.clients import UsersHTTPClient
from src.core.exceptions import NotFoundError
from src.modules.notifications.models import NotificationLog, NotificationTemplate
from src.modules.notifications.providers.base import NotificationProvider
from src.modules.notifications.repository import (
    NotificationLogRepository,
    NotificationTemplateRepository,
)
from src.modules.notifications.schemas.api import (
    TemplateCreate,
    TemplateUpdate,
)
from src.modules.notifications.template_engine import find_template, render


class NotificationService(BaseService[NotificationTemplateRepository]):
    """
    Сервис управления уведомлениями.

    Координирует работу с шаблонами, провайдерами и логами.
    """

    def __init__(
        self,
        template_repo: NotificationTemplateRepository,
        log_repo: NotificationLogRepository,
        provider: NotificationProvider,
    ) -> None:
        super().__init__(template_repo)
        self.log_repo = log_repo
        self.provider = provider
        self._users_client = UsersHTTPClient()

    # --- Шаблоны ---

    async def create_template(
        self, session: AsyncSession, data: TemplateCreate
    ) -> NotificationTemplate:
        """Создать шаблон уведомления."""
        return await self.repository.create(session, data)

    async def get_template(
        self, session: AsyncSession, template_id: uuid.UUID
    ) -> NotificationTemplate:
        """Получить шаблон по ID."""
        template = await self.repository.get_by_id(session, template_id)
        if not template:
            raise NotFoundError(detail="Шаблон не найден")
        return template

    async def get_templates(
        self, session: AsyncSession, skip: int = 0, limit: int = 100
    ) -> list[NotificationTemplate]:
        """Получить список шаблонов."""
        return await self.repository.get_all(session, skip, limit)

    async def update_template(
        self,
        session: AsyncSession,
        template_id: uuid.UUID,
        data: TemplateUpdate,
    ) -> NotificationTemplate:
        """Обновить шаблон."""
        template = await self.get_template(session, template_id)
        return await self.repository.update(session, template, data)

    async def delete_template(
        self, session: AsyncSession, template_id: uuid.UUID
    ) -> None:
        """Удалить шаблон."""
        template = await self.get_template(session, template_id)
        await self.repository.delete(session, template)

    # --- История ---

    async def get_history(
        self, session: AsyncSession, skip: int = 0, limit: int = 50
    ) -> list[NotificationLog]:
        """Получить историю уведомлений (для администраторов)."""
        return await self.log_repo.get_all(session, skip, limit)

    # --- Отправка ---

    async def send_notification(
        self,
        session: AsyncSession,
        auth_id: uuid.UUID,
        template_name: str,
        channel: str,
        body: dict,
        recipient: str | None = None,
    ) -> NotificationLog:
        """
        Отправить уведомление.

        1. Найти шаблон (БД → файлы)
        2. Рендерить Jinja2
        3. Отправить через провайдер
        4. Сохранить в лог

        Если recipient=None и channel="email", резолвим email по auth_id.
        """
        # Резолвим recipient если не указан и канал email
        if recipient is None and channel == "email":
            recipient = await self._users_client.resolve_user_by_auth_id(auth_id)
            if recipient is None:
                # Не удалось резолвить email — создаём лог с ошибкой
                log = await self.log_repo.create(session, {
                    "auth_id": auth_id,
                    "channel": channel,
                    "template_name": template_name,
                    "recipient": None,
                    "subject": template_name,
                    "body": str(body),
                    "status": "failed",
                    "error_message": "Не удалось получить email получателя",
                })
                return log

        # Ищем шаблон
        template_data = await find_template(session, template_name, channel)

        subject = ""
        rendered_body = ""

        if template_data:
            # Рендерим тело
            rendered_body = render(template_data["body_template"], body)

            # Рендерим тему (если есть)
            if template_data.get("subject_template"):
                subject = render(template_data["subject_template"], body)
        else:
            # Шаблон не найден — используем body как есть
            rendered_body = str(body)
            subject = template_name

        # Отправляем через провайдер
        status = "sent"
        error_message = None
        try:
            await self.provider.send(recipient, subject, rendered_body)
        except Exception as e:
            status = "failed"
            error_message = str(e)

        # Сохраняем в лог
        log = await self.log_repo.create(session, {
            "auth_id": auth_id,
            "channel": channel,
            "template_name": template_name,
            "recipient": recipient,
            "subject": subject,
            "body": rendered_body,
            "status": status,
            "error_message": error_message,
        })

        return log
