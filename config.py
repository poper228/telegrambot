import os

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
DB_PATH = os.environ.get("DB_PATH", "panini.db")

# Panini FIFA World Cup 2026 album: 980 stickers
# (9 intro + 11 FIFA Museum + 48 teams x 20)
MAX_STICKER = 980
MIN_STICKER = 1

# How many matches to show per search
MATCHES_PAGE_SIZE = 5

# Advertising
# Comma-separated Telegram user IDs who can manage ads
ADMIN_IDS: set[int] = {
    int(x) for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip().isdigit()
}
# Show an ad every N searches (0 = disabled)
AD_FREQUENCY = int(os.environ.get("AD_FREQUENCY", "3"))

# Telegram Mini App
# Public HTTPS URL where webapp/ is served (e.g. https://example.com)
WEBAPP_URL = os.environ.get("WEBAPP_URL", "")
# Port for the FastAPI web server
WEBAPP_PORT = int(os.environ.get("WEBAPP_PORT", "8000"))
