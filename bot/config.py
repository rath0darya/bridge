import os

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_ALLOWED_USER_IDS = {
    int(x)
    for x in os.getenv("TELEGRAM_ALLOWED_USER_IDS", "").split(",")
    if x.strip()
}

WS_HOST = os.getenv("WS_HOST", "0.0.0.0")
WS_PORT = int(os.getenv("WS_PORT", "8765"))

DATABASE_PATH = os.getenv("DATABASE_PATH", "/data/bot.sqlite3")

AGENT_SHARED_SECRET = os.getenv("AGENT_SHARED_SECRET", "changeme")

ALLOWED_COMMANDS = {
    "uptime",
    "whoami",
    "df -h",
}

COMMAND_TIMEOUT_SECONDS = int(os.getenv("COMMAND_TIMEOUT_SECONDS", "20"))
