"""MQTT payload schema v1.

One JSON object per message on `<base topic>/<group>`:
`{"v": 1, "group": "live", "regs": {"40004": 45, "44069": 21990, "44070": 0}}`.
Keys are decimal register ids; values are unsigned 16-bit words, or null when the read failed.
32-bit values are published as both words, under N and N+1, in the order the unit sends them (see register 48852).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Final

SCHEMA_VERSION: Final = 1
MAX_ADDRESS: Final = 0xFFFF


class PayloadError(ValueError):
    """Message does not follow the schema."""


@dataclass(frozen=True, slots=True)
class Message:
    group: str | None
    regs: dict[int, int | None]


def parse_payload(payload: str | bytes | bytearray) -> Message:
    try:
        data: Any = json.loads(payload)
    except (ValueError, UnicodeDecodeError) as err:
        raise PayloadError(f"not JSON: {err}") from err
    if not isinstance(data, dict):
        raise PayloadError("not a JSON object")
    version = data.get("v")
    if version != SCHEMA_VERSION:
        raise PayloadError(f"unsupported schema version {version!r}")
    group = data.get("group")
    if group is not None and not isinstance(group, str):
        raise PayloadError("group must be a string")
    raw = data.get("regs")
    if not isinstance(raw, dict):
        raise PayloadError("regs must be an object")
    regs: dict[int, int | None] = {}
    for key, value in raw.items():
        if not (isinstance(key, str) and key.isdigit() and 0 < int(key) <= MAX_ADDRESS):
            raise PayloadError(f"bad register id {key!r}")
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 0xFFFF):
            raise PayloadError(f"bad word for {key}: {value!r}")
        regs[int(key)] = value
    return Message(group, regs)


def build_payload(group: str, regs: dict[int, int | None]) -> str:
    """Inverse of parse_payload (fake publisher, tests)."""
    return json.dumps({"v": SCHEMA_VERSION, "group": group, "regs": {str(k): v for k, v in sorted(regs.items())}})
