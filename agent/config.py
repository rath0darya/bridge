import os

SERVER_WS_URL = os.getenv("SERVER_WS_URL", "ws://bot:8765")
DEVICE_ID = os.getenv("DEVICE_ID", "device-1")
AGENT_SHARED_SECRET = os.getenv("AGENT_SHARED_SECRET", "changeme")

ALLOWED_COMMANDS = {
    "uptime",
    "whoami",
    "df -h",
}

COMMAND_TIMEOUT_SECONDS = int(os.getenv("COMMAND_TIMEOUT_SECONDS", "20"))
