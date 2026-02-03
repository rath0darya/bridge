from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class CommandEnvelope:
    command_id: str
    device_id: str
    command: str
    timeout_s: int
    user_id: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "command",
            "command_id": self.command_id,
            "device_id": self.device_id,
            "command": self.command,
            "timeout_s": self.timeout_s,
            "user_id": self.user_id,
        }


@dataclass
class ResponseEnvelope:
    command_id: str
    device_id: str
    exit_code: int
    stdout: str
    stderr: str

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ResponseEnvelope":
        return cls(
            command_id=payload.get("command_id", ""),
            device_id=payload.get("device_id", ""),
            exit_code=int(payload.get("exit_code", 1)),
            stdout=payload.get("stdout", ""),
            stderr=payload.get("stderr", ""),
        )
