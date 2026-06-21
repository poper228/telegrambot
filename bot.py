import logging
from telegram import Update, WebAppInfo, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters

import database as db
from config import BOT_TOKEN, WEBAPP_URL
from keyboards import main_menu
from handlers.start import build_start_handler, cmd_help
from handlers.stickers import build_have_handler, build_need_handler
from handlers.search import build_search_handlers
from handlers.profile import build_profile_handler
from handlers.ads import build_ads_handlers

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def post_init(app: Application):
    await db.init_db()
    logger.info("Database ready.")


async def cmd_app(update: Update, ctx):
    """Open the Telegram Mini App."""
    if not WEBAPP_URL:
        await update.message.reply_text(
            "Mini App пока не настроен. Установи переменную WEBAPP_URL."
        )
        return
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("⚽ Открыть Panini 2026", web_app=WebAppInfo(url=WEBAPP_URL))
    ]])
    await update.message.reply_text(
        "Нажми кнопку, чтобы открыть приложение:", reply_markup=kb
    )


async def unknown_message(update: Update, ctx):
    await update.message.reply_text(
        "Не понимаю. Воспользуйся кнопками меню или /help.",
        reply_markup=main_menu(),
    )


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN environment variable is not set")

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    app.add_handler(build_start_handler())
    app.add_handler(build_have_handler())
    app.add_handler(build_need_handler())

    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("app", cmd_app))
    app.add_handler(MessageHandler(filters.Regex(r"^ℹ️ Помощь$"), cmd_help))
    app.add_handler(build_profile_handler())
    for h in build_search_handlers():
        app.add_handler(h)
    for h in build_ads_handlers():
        app.add_handler(h)

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown_message))

    logger.info("Bot started.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
