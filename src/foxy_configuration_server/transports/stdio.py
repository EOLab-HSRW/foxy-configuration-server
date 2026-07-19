"""FCP over process stdin/stdout, suitable for SSH execution."""
from __future__ import annotations
import os
from typing import Optional
from foxy_configuration_server.fcp import FCPApplication, SessionContext
from .base import FrameConnection, FrameEvent, serve_connection
from .framing import LineFramer


class StdioConnection(FrameConnection):
    def __init__(self) -> None:
        self.framer = LineFramer()
        self.closed = False

    def read_event(self) -> Optional[FrameEvent]:
        while True:
            event = self.framer.pop()
            if event is not None:
                return event
            chunk = os.read(0, 4096)
            if not chunk:
                return None
            self.framer.feed(chunk)

    def write_frame(self, frame: bytes) -> None:
        os.write(1, frame + b"\n")

    def close(self) -> None:
        self.closed = True


def serve_stdio(application: FCPApplication, principal: Optional[str] = None) -> None:
    serve_connection(application, StdioConnection(), SessionContext(transport="stdio", principal=principal))
