import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

import database as db
from config import BOT_TOKEN
from keyboards import main_menu
from handlers.start import build_start_handler, cmd_help
from handlers.stickers import build_have_handler, build_need_handler
from handlers.search import build_search_handlers
from handlers.profile import build_profile_handler

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def post_init(app: Application):
    await db.init_db()
    logger.info("Database ready.")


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

    # conversation handlers (order matters)
    app.add_handler(build_start_handler())
    app.add_handler(build_have_handler())
    app.add_handler(build_need_handler())

    # simple handlers
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(MessageHandler(filters.Regex(r"^ℹ️ Помощь$"), cmd_help))
    app.add_handler(build_profile_handler())
    for h in build_search_handlers():
        app.add_handler(h)

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown_message))

    logger.info("Bot started.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
