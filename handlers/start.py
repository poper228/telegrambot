from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters

import database as db
from config import MAX_STICKER
from keyboards import main_menu

WAITING_CITY = 1


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    existing = await db.get_user(user.id)
    await db.upsert_user(user.id, user.username, user.first_name)

    if existing:
        await update.message.reply_text(
            f"С возвращением, {user.first_name}! 👋\n"
            "Используй меню ниже для управления коллекцией.",
            reply_markup=main_menu(),
        )
        return ConversationHandler.END

    await update.message.reply_text(
        "👋 Привет! Я бот для обмена наклейками *Panini FIFA World Cup 2026*.\n\n"
        "Здесь ты можешь:\n"
        "• Отметить дубли, которые готов обменять\n"
        "• Отметить наклейки, которых тебе не хватает\n"
        "• Найти людей для взаимного обмена\n\n"
        "Для начала — напиши свой *город* (необязательно, но помогает искать обменников рядом). "
        "Или отправь /skip чтобы пропустить.",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )
    return WAITING_CITY


async def receive_city(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    city = update.message.text.strip()
    if len(city) > 100:
        await update.message.reply_text("Слишком длинное название города, попробуй ещё раз.")
        return WAITING_CITY
    await db.set_user_city(update.effective_user.id, city)
    await update.message.reply_text(
        f"Отлично, город *{city}* сохранён! 🏙\n\n"
        "Теперь добавь свои дубли через кнопку *«📦 Мои дубли»*.",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )
    return ConversationHandler.END


async def skip_city(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Хорошо, без города. Начнём!\n\n"
        "Добавь свои дубли через кнопку *«📦 Мои дубли»*.",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )
    return ConversationHandler.END


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "*Panini 2026 — бот для обмена наклейками*\n\n"
        "📦 *Мои дубли* — наклейки, которые ты готов отдать\n"
        "🎯 *Мне нужны* — наклейки, которых тебе не хватает\n"
        "🔍 *Найти обмен* — люди, с которыми выгодно обменяться\n"
        "👤 *Профиль* — твоя статистика\n\n"
        "Вводить номера можно так:\n"
        "`5` — одна наклейка\n"
        "`1-10` — диапазон\n"
        "`1, 5-8, 12` — несколько через запятую\n\n"
        f"Номера наклеек: 1–{MAX_STICKER}",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )


def build_start_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("start", cmd_start)],
        states={
            WAITING_CITY: [
                CommandHandler("skip", skip_city),
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_city),
            ]
        },
        fallbacks=[CommandHandler("skip", skip_city)],
    )
