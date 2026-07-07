"""
Клавиатуры для Telegram-бота.

Reply-клавиатура — главное меню.
Inline-клавиатура — контекстные действия (подписки, офферы).
"""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)


def get_main_keyboard() -> ReplyKeyboardMarkup:
    """Главная Reply-клавиатура с основными командами."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Мои подписки")],
            [KeyboardButton(text="🔍 Найти работу")],
            [KeyboardButton(text="⚙️ Настройки")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие...",
    )


def get_subscription_inline_keyboard(
    subscription_id: str,
) -> InlineKeyboardMarkup:
    """Inline-клавиатура для управления подпиской."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✏️ Редактировать",
                    callback_data=f"edit_sub:{subscription_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отписаться",
                    callback_data=f"unsub:{subscription_id}",
                ),
            ],
        ]
    )


def get_offer_inline_keyboard(offer_id: str) -> InlineKeyboardMarkup:
    """Inline-клавиатура для предложения о работе."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👀 Подробнее",
                    callback_data=f"offer:{offer_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🔔 Подписаться на похожие",
                    callback_data=f"subscribe_similar:{offer_id}",
                ),
            ],
        ]
    )


def get_confirm_keyboard() -> InlineKeyboardMarkup:
    """Inline-клавиатура подтверждения действия."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data="confirm"),
                InlineKeyboardButton(text="❌ Нет", callback_data="cancel"),
            ],
        ]
    )
