import asyncio
import json
import shlex
import subprocess
from typing import Tuple

import websockets

from config import (
    AGENT_SHARED_SECRET,
    ALLOWED_COMMANDS,
    COMMAND_TIMEOUT_SECONDS,
    DEVICE_ID,
    SERVER_WS_URL,
)
from protocols import CommandEnvelope, ResponseEnvelope


def validate_command(command: str) -> bool:
    return command in ALLOWED_COMMANDS


def run_command(command: str, timeout_s: int) -> Tuple[int, str, str]:
    try:
        args = shlex.split(command)
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        return completed.returncode, completed.stdout.strip(), completed.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "Command timed out"


async def handle_command(websocket: websockets.WebSocketClientProtocol, payload: dict) -> None:
    command = CommandEnvelope.from_dict(payload)

    if not validate_command(command.command):
        response = ResponseEnvelope(
            command_id=command.command_id,
            device_id=DEVICE_ID,
            exit_code=126,
            stdout="",
            stderr="Command not allowed",
        )
        await websocket.send(json.dumps(response.to_dict()))
        return

    exit_code, stdout, stderr = run_command(
        command.command, min(command.timeout_s, COMMAND_TIMEOUT_SECONDS)
    )

    response = ResponseEnvelope(
        command_id=command.command_id,
        device_id=DEVICE_ID,
        exit_code=exit_code,
        stdout=stdout,
        stderr=stderr,
    )
    await websocket.send(json.dumps(response.to_dict()))


async def agent_loop() -> None:
    async with websockets.connect(SERVER_WS_URL) as websocket:
        hello = {"type": "hello", "device_id": DEVICE_ID, "secret": AGENT_SHARED_SECRET}
        await websocket.send(json.dumps(hello))

        async for message in websocket:
            payload = json.loads(message)
            if payload.get("type") == "command":
                await handle_command(websocket, payload)


if __name__ == "__main__":
    asyncio.run(agent_loop())
