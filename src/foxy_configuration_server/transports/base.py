"""Transport contracts and the generic connection-serving loop."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Protocol
from foxy_configuration_server.fcp import FCPApplication, SessionContext


@dataclass(frozen=True)
class FrameEvent:
    frame: Optional[bytes] = None
    error: Optional[str] = None


class FrameConnection(Protocol):
    def read_event(self) -> Optional[FrameEvent]: ...
    def write_frame(self, frame: bytes) -> None: ...
    def close(self) -> None: ...


def serve_connection(application: FCPApplication, connection: FrameConnection, context: SessionContext) -> None:
    protocol = application.open_session(context)
    try:
        while True:
            event = connection.read_event()
            if event is None:
                return
            if event.error is not None:
                response = protocol.frame_error(event.error)
            elif event.frame is None:
                continue
            else:
                response = protocol.handle_frame(event.frame)
            connection.write_frame(response)
    finally:
        connection.close()
