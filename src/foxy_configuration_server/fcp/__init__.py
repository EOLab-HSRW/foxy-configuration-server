"""Public FCP core API."""
from .codec import MAX_FRAME_BYTES, MAX_REQUEST_ID, PROTOCOL_VERSION, decode_frame, encode_message
from .core import FCPApplication, FCPConnection
from .errors import ProtocolError
from .registry import OperationRegistry
from .session import Session, SessionContext

__all__ = [
    "FCPApplication", "FCPConnection", "OperationRegistry", "ProtocolError",
    "Session", "SessionContext", "PROTOCOL_VERSION", "MAX_FRAME_BYTES",
    "MAX_REQUEST_ID", "decode_frame", "encode_message",
]
