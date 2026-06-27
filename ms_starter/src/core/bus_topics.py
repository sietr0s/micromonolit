"""
Конфигурация топиков шины сообщений.

Единая точка определения всех топиков — исключает
хардкод строк в разных модулях и опечатки.
При добавлении нового события — добавляем топик сюда.
"""


class BusTopics:
    """Реестр топиков шины сообщений."""

    # Модуль Auth
    USER_REGISTERED: str = "user.registered"
    USER_LOGGED_IN: str = "user.logged_in"

    # Модуль Users
    PROFILE_CREATED: str = "profile.created"
    PROFILE_UPDATED: str = "profile.updated"
    PROFILE_DELETED: str = "profile.deleted"

    # Модуль TelegramClients
    TG_MESSAGE_RECEIVED: str = "tg.message.received"
    TG_MESSAGE_SEND: str = "tg.message.send"
    TG_ACCOUNT_CONNECTED: str = "tg.account.connected"
    TG_ACCOUNT_DISCONNECTED: str = "tg.account.disconnected"

    # Модуль Notifications
    NOTIFICATION_SEND: str = "notification.send"

    # Модуль Media
    MEDIA_UPLOADED: str = "media.uploaded"
    MEDIA_DELETED: str = "media.deleted"
