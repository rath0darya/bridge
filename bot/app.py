import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict

import websockets
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from config import (
    AGENT_SHARED_SECRET,
    ALLOWED_COMMANDS,
    COMMAND_TIMEOUT_SECONDS,
    DATABASE_PATH,
    TELEGRAM_ALLOWED_USER_IDS,
    TELEGRAM_BOT_TOKEN,
    WS_HOST,
    WS_PORT,
)
from protocols import CommandEnvelope, ResponseEnvelope
from storage import add_audit_log, get_device_last_seen, init_db, update_last_seen, upsert_device


class AgentConnection:
    def __init__(self, device_id: str, websocket: websockets.WebSocketServerProtocol):
        self.device_id = device_id
        self.websocket = websocket


class BotState:
    def __init__(self) -> None:
        self.connections: Dict[str, AgentConnection] = {}
        self.pending: Dict[str, asyncio.Future] = {}


state = BotState()


def validate_user(update: Update) -> bool:
    user_id = update.effective_user.id if update.effective_user else 0
    return user_id in TELEGRAM_ALLOWED_USER_IDS


def validate_command(command: str) -> bool:
    return command in ALLOWED_COMMANDS


async def handle_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not validate_user(update):
        await update.message.reply_text("Unauthorized")
        return

    if len(context.args) < 1:
        await update.message.reply_text("Usage: /status <device_id>")
        return

    device_id = context.args[0]
    last_seen = get_device_last_seen(DATABASE_PATH, device_id)
    online = device_id in state.connections
    status = "online" if online else "offline"
    await update.message.reply_text(
        f"Device {device_id} is {status}. Last seen: {last_seen or 'never'}"
    )


async def handle_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not validate_user(update):
        await update.message.reply_text("Unauthorized")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Usage: /cmd <device_id> <command>")
        return

    device_id = context.args[0]
    command = " ".join(context.args[1:])

    if not validate_command(command):
        await update.message.reply_text("Command not allowed")
        return

    if device_id not in state.connections:
        await update.message.reply_text("Device offline")
        return

    command_id = str(uuid.uuid4())
    envelope = CommandEnvelope(
        command_id=command_id,
        device_id=device_id,
        command=command,
        timeout_s=COMMAND_TIMEOUT_SECONDS,
        user_id=update.effective_user.id,
    )

    future: asyncio.Future = asyncio.get_event_loop().create_future()
    state.pending[command_id] = future

    await state.connections[device_id].websocket.send(json.dumps(envelope.to_dict()))
    add_audit_log(
        DATABASE_PATH,
        command_id=command_id,
        device_id=device_id,
        user_id=update.effective_user.id,
        command=command,
        status="sent",
    )

    try:
        response: ResponseEnvelope = await asyncio.wait_for(
            future, timeout=COMMAND_TIMEOUT_SECONDS
        )
    except asyncio.TimeoutError:
        add_audit_log(
            DATABASE_PATH,
            command_id=command_id,
            device_id=device_id,
            user_id=update.effective_user.id,
            command=command,
            status="timeout",
        )
        await update.message.reply_text("Command timed out")
        return
    finally:
        state.pending.pop(command_id, None)

    add_audit_log(
        DATABASE_PATH,
        command_id=command_id,
        device_id=device_id,
        user_id=update.effective_user.id,
        command=command,
        status="completed",
    )

    output = f"Exit: {response.exit_code}\nSTDOUT:\n{response.stdout}\nSTDERR:\n{response.stderr}"
    await update.message.reply_text(output[:4000])


async def agent_handler(websocket: websockets.WebSocketServerProtocol) -> None:
    hello_raw = await websocket.recv()
    hello = json.loads(hello_raw)

    if hello.get("type") != "hello":
        await websocket.close(code=4001, reason="invalid hello")
        return

    device_id = hello.get("device_id")
    secret = hello.get("secret")

    if secret != AGENT_SHARED_SECRET:
        await websocket.close(code=4002, reason="unauthorized")
        return

    state.connections[device_id] = AgentConnection(device_id, websocket)
    upsert_device(DATABASE_PATH, device_id, datetime.utcnow().isoformat())

    try:
        async for message in websocket:
            payload = json.loads(message)
            if payload.get("type") == "response":
                response = ResponseEnvelope.from_dict(payload)
                update_last_seen(DATABASE_PATH, response.device_id)
                future = state.pending.get(response.command_id)
                if future and not future.done():
                    future.set_result(response)
    finally:
        state.connections.pop(device_id, None)


async def main() -> None:
    init_db(DATABASE_PATH)

    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required")

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    application.add_handler(CommandHandler("cmd", handle_cmd))
    application.add_handler(CommandHandler("status", handle_status))

    ws_server = await websockets.serve(agent_handler, WS_HOST, WS_PORT)

    async with application:
        await application.start()
        await application.updater.start_polling()
        await application.updater.wait()

    ws_server.close()
    await ws_server.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
