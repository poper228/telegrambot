"""Admin commands for managing ads shown to users."""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

import database as db
from config import ADMIN_IDS


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def _ad_preview(ad: dict) -> str:
    status = "✅" if ad["active"] else "🔴"
    line = f"{status} #{ad['ad_id']} — {ad['text'][:60]}"
    if ad["button_text"]:
        line += f"\n   [{ad['button_text']}]({ad['button_url']})"
    return line


async def cmd_addad(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """
    /addad <text>
    /addad <text> | <button_text> | <url>
    """
    if not _is_admin(update.effective_user.id):
        return

    raw = " ".join(ctx.args).strip() if ctx.args else ""
    if not raw:
        await update.message.reply_text(
            "Использование:\n"
            "/addad Текст объявления\n"
            "/addad Текст | Кнопка | https://example.com"
        )
        return

    parts = [p.strip() for p in raw.split("|")]
    text = parts[0]
    button_text = parts[1] if len(parts) >= 3 else None
    button_url = parts[2] if len(parts) >= 3 else None

    if button_text and not button_url:
        await update.message.reply_text("Укажи оба поля: текст кнопки и URL через |")
        return

    ad_id = await db.create_ad(text, button_text, button_url)
    await update.message.reply_text(f"✅ Реклама #{ad_id} добавлена.")


async def cmd_listads(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not _is_admin(update.effective_user.id):
        return

    ads = await db.get_all_ads()
    if not ads:
        await update.message.reply_text("Нет объявлений.")
        return

    lines = ["*Все объявления:*\n"]
    buttons = []
    for ad in ads:
        lines.append(_ad_preview(ad))
        toggle_label = "🔴 Выкл" if ad["active"] else "✅ Вкл"
        buttons.append([
            InlineKeyboardButton(f"#{ad['ad_id']} {toggle_label}", callback_data=f"ad_toggle:{ad['ad_id']}"),
            InlineKeyboardButton(f"#{ad['ad_id']} 🗑", callback_data=f"ad_delete:{ad['ad_id']}"),
        ])

    await update.message.reply_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(buttons),
        disable_web_page_preview=True,
    )


async def ad_toggle_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not _is_admin(q.from_user.id):
        await q.answer("Нет доступа.")
        return
    await q.answer()
    ad_id = int(q.data.split(":")[1])
    ads = await db.get_all_ads()
    ad = next((a for a in ads if a["ad_id"] == ad_id), None)
    if not ad:
        await q.answer("Не найдено.")
        return
    await db.toggle_ad(ad_id, not ad["active"])
    await q.answer("Статус изменён.")
    # refresh the list
    ctx.args = []
    await cmd_listads(update, ctx)


async def ad_delete_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not _is_admin(q.from_user.id):
        await q.answer("Нет доступа.")
        return
    await q.answer()
    ad_id = int(q.data.split(":")[1])
    await db.delete_ad(ad_id)
    await q.answer(f"Объявление #{ad_id} удалено.")
    ctx.args = []
    await cmd_listads(update, ctx)


def build_ads_handlers():
    return [
        CommandHandler("addad", cmd_addad),
        CommandHandler("listads", cmd_listads),
        CallbackQueryHandler(ad_toggle_callback, pattern=r"^ad_toggle:\d+$"),
        CallbackQueryHandler(ad_delete_callback, pattern=r"^ad_delete:\d+$"),
    ]
