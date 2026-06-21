"""Handlers for managing 'have' and 'need' sticker lists."""
from telegram import Update
from telegram.ext import (
    ContextTypes, ConversationHandler, CommandHandler,
    MessageHandler, CallbackQueryHandler, filters,
)

import database as db
from keyboards import main_menu, sticker_actions, confirm_clear
from sticker_parser import parse_sticker_input, format_sticker_list

# ConversationHandler states
(
    HAVE_MENU, HAVE_ADD, HAVE_REMOVE,
    NEED_MENU, NEED_ADD, NEED_REMOVE,
) = range(6)


# ─── helpers ──────────────────────────────────────────────────────────────────

def _ensure_registered(func):
    """Decorator: silently register user if not yet in DB before handling."""
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        await db.upsert_user(user.id, user.username, user.first_name)
        return await func(update, ctx)
    return wrapper


async def _send_have_menu(update: Update, user_id: int):
    rows = await db.get_stickers_have(user_id)
    nums = [r["sticker_number"] for r in rows]
    total_dupes = sum(r["quantity"] for r in rows)
    text = (
        f"*📦 Мои дубли* — {len(nums)} шт. ({total_dupes} экз.)\n\n"
        + (f"`{format_sticker_list(nums)}`" if nums else "_список пуст_")
        + "\n\nЧто хочешь сделать?"
    )
    kb = sticker_actions("have")
    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)
    else:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=kb)


async def _send_need_menu(update: Update, user_id: int):
    nums = await db.get_stickers_need(user_id)
    text = (
        f"*🎯 Мне нужны* — {len(nums)} шт.\n\n"
        + (f"`{format_sticker_list(nums)}`" if nums else "_список пуст_")
        + "\n\nЧто хочешь сделать?"
    )
    kb = sticker_actions("need")
    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)
    else:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=kb)


# ─── HAVE section ─────────────────────────────────────────────────────────────

@_ensure_registered
async def open_have(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await _send_have_menu(update, update.effective_user.id)
    return HAVE_MENU


async def have_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    action = q.data.split(":")[1]

    if action == "add":
        await q.edit_message_text(
            "Введи номера наклеек, которые хочешь *добавить* в дубли.\n\n"
            "Примеры: `5`, `1-10`, `1, 5-8, 12`\n"
            "Отправь /cancel для отмены.",
            parse_mode="Markdown",
        )
        return HAVE_ADD

    if action == "remove":
        await q.edit_message_text(
            "Введи номера наклеек, которые хочешь *убрать* из дублей.\n\n"
            "Отправь /cancel для отмены.",
            parse_mode="Markdown",
        )
        return HAVE_REMOVE

    if action == "clear":
        await q.edit_message_text(
            "Удалить *все* дубли из списка?",
            parse_mode="Markdown",
            reply_markup=confirm_clear("have"),
        )
        return HAVE_MENU

    if action == "clear_confirm":
        await db.clear_stickers_have(update.effective_user.id)
        await q.answer("Список дублей очищен ✅", show_alert=True)
        await _send_have_menu(update, update.effective_user.id)
        return HAVE_MENU

    if action == "cancel":
        await _send_have_menu(update, update.effective_user.id)
        return HAVE_MENU


async def have_add_input(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    nums, errors = parse_sticker_input(update.message.text)
    uid = update.effective_user.id
    if nums:
        await db.add_stickers_have(uid, nums)
    reply = ""
    if nums:
        reply += f"✅ Добавлено {len(nums)} наклеек: `{format_sticker_list(nums)}`\n"
    if errors:
        reply += "\n⚠️ Не распознаны:\n" + "\n".join(f"• {e}" for e in errors[:5])
    if not nums and not errors:
        reply = "Не нашёл ни одного номера."
    await update.message.reply_text(reply, parse_mode="Markdown")
    await _send_have_menu(update, uid)
    return HAVE_MENU


async def have_remove_input(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    nums, errors = parse_sticker_input(update.message.text)
    uid = update.effective_user.id
    if nums:
        await db.remove_stickers_have(uid, nums)
    reply = ""
    if nums:
        reply += f"✅ Убрано {len(nums)} наклеек: `{format_sticker_list(nums)}`\n"
    if errors:
        reply += "\n⚠️ Не распознаны:\n" + "\n".join(f"• {e}" for e in errors[:5])
    await update.message.reply_text(reply, parse_mode="Markdown")
    await _send_have_menu(update, uid)
    return HAVE_MENU


# ─── NEED section ─────────────────────────────────────────────────────────────

@_ensure_registered
async def open_need(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await _send_need_menu(update, update.effective_user.id)
    return NEED_MENU


async def need_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    action = q.data.split(":")[1]

    if action == "add":
        await q.edit_message_text(
            "Введи номера наклеек, которых тебе *не хватает*.\n\n"
            "Примеры: `5`, `1-10`, `1, 5-8, 12`\n"
            "Отправь /cancel для отмены.",
            parse_mode="Markdown",
        )
        return NEED_ADD

    if action == "remove":
        await q.edit_message_text(
            "Введи номера наклеек, которые хочешь *убрать* из списка нужных.\n\n"
            "Отправь /cancel для отмены.",
            parse_mode="Markdown",
        )
        return NEED_REMOVE

    if action == "clear":
        await q.edit_message_text(
            "Удалить *все* нужные наклейки из списка?",
            parse_mode="Markdown",
            reply_markup=confirm_clear("need"),
        )
        return NEED_MENU

    if action == "clear_confirm":
        await db.clear_stickers_need(update.effective_user.id)
        await q.answer("Список нужных наклеек очищен ✅", show_alert=True)
        await _send_need_menu(update, update.effective_user.id)
        return NEED_MENU

    if action == "cancel":
        await _send_need_menu(update, update.effective_user.id)
        return NEED_MENU


async def need_add_input(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    nums, errors = parse_sticker_input(update.message.text)
    uid = update.effective_user.id
    if nums:
        await db.add_stickers_need(uid, nums)
    reply = ""
    if nums:
        reply += f"✅ Добавлено {len(nums)} наклеек: `{format_sticker_list(nums)}`\n"
    if errors:
        reply += "\n⚠️ Не распознаны:\n" + "\n".join(f"• {e}" for e in errors[:5])
    await update.message.reply_text(reply, parse_mode="Markdown")
    await _send_need_menu(update, uid)
    return NEED_MENU


async def need_remove_input(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    nums, errors = parse_sticker_input(update.message.text)
    uid = update.effective_user.id
    if nums:
        await db.remove_stickers_need(uid, nums)
    reply = ""
    if nums:
        reply += f"✅ Убрано {len(nums)} наклеек: `{format_sticker_list(nums)}`\n"
    if errors:
        reply += "\n⚠️ Не распознаны:\n" + "\n".join(f"• {e}" for e in errors[:5])
    await update.message.reply_text(reply, parse_mode="Markdown")
    await _send_need_menu(update, uid)
    return NEED_MENU


# ─── cancel fallback ──────────────────────────────────────────────────────────

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Отменено.", reply_markup=main_menu())
    return ConversationHandler.END


# ─── conversation builders ────────────────────────────────────────────────────

def build_have_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r"^📦 Мои дубли$"), open_have)],
        states={
            HAVE_MENU: [CallbackQueryHandler(have_callback, pattern=r"^have:")],
            HAVE_ADD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, have_add_input),
                CallbackQueryHandler(have_callback, pattern=r"^have:"),
            ],
            HAVE_REMOVE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, have_remove_input),
                CallbackQueryHandler(have_callback, pattern=r"^have:"),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )


def build_need_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r"^🎯 Мне нужны$"), open_need)],
        states={
            NEED_MENU: [CallbackQueryHandler(need_callback, pattern=r"^need:")],
            NEED_ADD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, need_add_input),
                CallbackQueryHandler(need_callback, pattern=r"^need:"),
            ],
            NEED_REMOVE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, need_remove_input),
                CallbackQueryHandler(need_callback, pattern=r"^need:"),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
