# Bridge Bot + Agent MVP

This repository provides a minimal, secure-by-default Telegram bot and device agent system. It uses a central bot server (Telegram + WebSocket listener) and device agents that connect outbound to execute a strict allowlist of commands.

## Repository Structure

```
.
├── agent
│   ├── agent.py
│   ├── config.py
│   ├── protocols.py
│   ├── requirements.txt
│   └── Dockerfile
├── bot
│   ├── app.py
│   ├── config.py
│   ├── protocols.py
│   ├── storage.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## MVP Features

- Telegram bot for `/cmd` and `/status`.
- Device agent connects via WebSocket and executes allowlisted commands only.
- SQLite persistence for devices and audit logs.
- Timeouts and output truncation to prevent abuse.

## Local Setup

### Prerequisites

- Docker + Docker Compose
- A Telegram bot token (from BotFather)
- Your Telegram user ID

### Environment Variables

Create a `.env` file in the repo root:

```
TELEGRAM_BOT_TOKEN=123456:abcdef...
TELEGRAM_ALLOWED_USER_IDS=123456789
AGENT_SHARED_SECRET=replace-with-strong-secret
```

### Run with Docker Compose

```
docker compose up --build
```

### Verify

1. In Telegram, message your bot:
   - `/status device-1`
   - `/cmd device-1 uptime`
2. You should receive a response with stdout/stderr and exit code.

## Local (Non-Docker) Run

### Bot

```
cd bot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
TELEGRAM_BOT_TOKEN=... TELEGRAM_ALLOWED_USER_IDS=... AGENT_SHARED_SECRET=... python app.py
```

### Agent

```
cd agent
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
SERVER_WS_URL=ws://localhost:8765 DEVICE_ID=device-1 AGENT_SHARED_SECRET=... python agent.py
```

## Extensibility Notes

- Add per-device allowlists by extending the `devices` table and loading policy on connect.
- Introduce E2EE by encrypting `command` payloads with device public keys.
- Swap WebSocket transport with gRPC for stronger typed interfaces.

## Testing Hooks

- Wrap `run_command` in the agent to use a mock executor for tests.
- Add tests for command validation and DB persistence using pytest.
