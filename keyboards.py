from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["📦 Мои дубли", "🎯 Мне нужны"],
            ["🔍 Найти обмен", "👤 Профиль"],
            ["ℹ️ Помощь"],
        ],
        resize_keyboard=True,
    )


def matches_pagination(offset: int, total: int, page_size: int) -> InlineKeyboardMarkup | None:
    buttons = []
    if offset > 0:
        buttons.append(InlineKeyboardButton("⬅️ Назад", callback_data=f"matches:{offset - page_size}"))
    if offset + page_size < total:
        buttons.append(InlineKeyboardButton("Вперёд ➡️", callback_data=f"matches:{offset + page_size}"))
    if not buttons:
        return None
    return InlineKeyboardMarkup([buttons])


def sticker_actions(section: str) -> InlineKeyboardMarkup:
    """section: 'have' or 'need'"""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("➕ Добавить", callback_data=f"{section}:add"),
            InlineKeyboardButton("➖ Убрать", callback_data=f"{section}:remove"),
        ],
        [InlineKeyboardButton("🗑 Очистить всё", callback_data=f"{section}:clear")],
    ])


def confirm_clear(section: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Да, очистить", callback_data=f"{section}:clear_confirm"),
        InlineKeyboardButton("❌ Отмена", callback_data=f"{section}:cancel"),
    ]])
