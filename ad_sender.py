"""Send a random ad to a user if it's time (based on search_count % AD_FREQUENCY)."""
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import TelegramError

import database as db
from config import AD_FREQUENCY


async def maybe_send_ad(bot: Bot, user_id: int):
    if AD_FREQUENCY <= 0:
        return

    count = await db.increment_search_count(user_id)
    if count % AD_FREQUENCY != 0:
        return

    ad = await db.get_random_active_ad()
    if not ad:
        return

    kb = None
    if ad["button_text"] and ad["button_url"]:
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton(ad["button_text"], url=ad["button_url"])
        ]])

    try:
        await bot.send_message(
            chat_id=user_id,
            text=f"📢 *Реклама*\n\n{ad['text']}",
            parse_mode="Markdown",
            reply_markup=kb,
            disable_web_page_preview=False,
        )
    except TelegramError:
        pass
