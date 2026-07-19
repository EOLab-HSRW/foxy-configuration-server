"""JSON frame codec. Delimiter handling belongs to the stream transport."""
from __future__ import annotations
import json
from typing import Any, Mapping

PROTOCOL_VERSION = 1
MAX_FRAME_BYTES = 16 * 1024
MAX_REQUEST_ID = 0xFFFFFFFF


def decode_frame(frame: bytes) -> Any:
    if len(frame) > MAX_FRAME_BYTES:
        raise ValueError("frame_too_large")
    try:
        text = frame.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("invalid_utf8") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("invalid_json") from exc


def encode_message(message: Mapping[str, Any]) -> bytes:
    return json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
