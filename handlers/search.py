"""Find trade partners — mutual matches only."""
from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, CallbackQueryHandler, filters

import database as db
from ad_sender import maybe_send_ad
from config import MATCHES_PAGE_SIZE
from keyboards import main_menu, matches_pagination
from sticker_parser import format_sticker_list


def _match_text(m: dict) -> str:
    they_have = [int(x) for x in m["they_have_i_need"].split(",")]
    they_need = [int(x) for x in m["they_need_i_have"].split(",")]

    name = m["first_name"]
    if m["username"]:
        name = f"[{name}](tg://user?id={m['user_id']})"
    city = f" · {m['city']}" if m["city"] else ""

    return (
        f"👤 *{name}*{city}\n"
        f"  Даст тебе ({len(they_have)}): `{format_sticker_list(they_have)}`\n"
        f"  Возьмёт у тебя ({len(they_need)}): `{format_sticker_list(they_need)}`"
    )


async def _show_matches(update: Update, user_id: int, offset: int):
    total = await db.count_matches(user_id)

    if total == 0:
        text = (
            "😔 Пока нет подходящих для обмена.\n\n"
            "Убедись, что ты добавил дубли (*📦 Мои дубли*) "
            "и список нужных (*🎯 Мне нужны*)."
        )
        kb = None
    else:
        matches = await db.find_matches(user_id, offset=offset, limit=MATCHES_PAGE_SIZE)
        lines = [f"*🔍 Найдено обменников: {total}*\n"]
        for i, m in enumerate(matches, start=offset + 1):
            lines.append(f"{i}. {_match_text(m)}")
        text = "\n\n".join(lines)
        kb = matches_pagination(offset, total, MATCHES_PAGE_SIZE)

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=kb, disable_web_page_preview=True
        )
    else:
        await update.message.reply_text(
            text, parse_mode="Markdown", reply_markup=kb, disable_web_page_preview=True
        )


async def open_search(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await db.upsert_user(user.id, user.username, user.first_name)
    await _show_matches(update, user.id, offset=0)
    await maybe_send_ad(ctx.bot, user.id)


async def search_page_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    offset = int(q.data.split(":")[1])
    await _show_matches(update, update.effective_user.id, offset=offset)


def build_search_handlers():
    return [
        MessageHandler(filters.Regex(r"^🔍 Найти обмен$"), open_search),
        CallbackQueryHandler(search_page_callback, pattern=r"^matches:\d+$"),
    ]
