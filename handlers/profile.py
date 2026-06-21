from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, filters

import database as db
from config import MAX_STICKER
from keyboards import main_menu
from sticker_parser import format_sticker_list


async def open_profile(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await db.upsert_user(user.id, user.username, user.first_name)

    info = await db.get_user(user.id)
    rows_have = await db.get_stickers_have(user.id)
    nums_need = await db.get_stickers_need(user.id)
    matches = await db.count_matches(user.id)

    have_count = len(rows_have)
    have_total = sum(r["quantity"] for r in rows_have)
    need_count = len(nums_need)
    city = info["city"] or "не указан"

    completion = 100 * (MAX_STICKER - need_count) / MAX_STICKER if MAX_STICKER else 0
    bar_filled = int(completion / 5)
    bar = "█" * bar_filled + "░" * (20 - bar_filled)

    stats = await db.get_stats()

    text = (
        f"*👤 Профиль*\n\n"
        f"Имя: {user.first_name}\n"
        f"Город: {city}\n\n"
        f"📦 Дублей: {have_count} позиций ({have_total} экз.)\n"
        f"🎯 Нужно: {need_count} наклеек\n"
        f"🔍 Совпадений для обмена: {matches}\n\n"
        f"*Прогресс альбома:*\n"
        f"`{bar}` {completion:.0f}%\n\n"
        f"_Всего пользователей бота: {stats['users']}_"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu())


def build_profile_handler() -> MessageHandler:
    return MessageHandler(filters.Regex(r"^👤 Профиль$"), open_profile)
