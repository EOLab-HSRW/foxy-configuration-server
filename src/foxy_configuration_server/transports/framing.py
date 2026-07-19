"""Incremental LF-delimited frame extraction."""
from __future__ import annotations
from collections import deque
from typing import Deque, Optional
from foxy_configuration_server.fcp import MAX_FRAME_BYTES
from .base import FrameEvent


class LineFramer:
    def __init__(self, maximum: int = MAX_FRAME_BYTES) -> None:
        self.maximum = maximum
        self._buffer = bytearray()
        self._events: Deque[FrameEvent] = deque()
        self._discarding = False

    def feed(self, data: bytes) -> None:
        for byte in data:
            if self._discarding:
                if byte == 0x0A:
                    self._discarding = False
                    self._events.append(FrameEvent(error="frame_too_large"))
                continue
            if byte == 0x0A:
                frame = bytes(self._buffer)
                self._buffer.clear()
                if frame.endswith(b"\r"):
                    frame = frame[:-1]
                if frame:
                    self._events.append(FrameEvent(frame=frame))
                continue
            self._buffer.append(byte)
            if len(self._buffer) > self.maximum:
                self._buffer.clear()
                self._discarding = True

    def pop(self) -> Optional[FrameEvent]:
        return self._events.popleft() if self._events else None
