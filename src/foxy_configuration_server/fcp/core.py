"""Transport-neutral Foxy Configuration Protocol application core."""
from __future__ import annotations
import logging
from typing import Any, Callable, Dict, Mapping, Optional, Tuple
from .codec import MAX_FRAME_BYTES, MAX_REQUEST_ID, PROTOCOL_VERSION, decode_frame, encode_message
from .errors import ProtocolError
from .registry import OperationRegistry
from .session import Session, SessionContext

RegistryFactory = Callable[[SessionContext], OperationRegistry]


class FCPApplication:
    """Creates an isolated protocol session and registry for each connection."""

    def __init__(self, registry_factory: RegistryFactory, logger: Optional[logging.Logger] = None) -> None:
        self._registry_factory = registry_factory
        self._logger = logger or logging.getLogger("fcp")

    def open_session(self, context: SessionContext) -> "FCPConnection":
        registry = self._registry_factory(context)
        if not isinstance(registry, OperationRegistry):
            raise TypeError("registry factory must return OperationRegistry")
        return FCPConnection(registry.freeze(), Session(context=context), self._logger)


class FCPConnection:
    """Protocol state for exactly one transport connection."""

    def __init__(self, registry: OperationRegistry, session: Session, logger: logging.Logger) -> None:
        self.registry = registry
        self.session = session
        self.logger = logger

    @staticmethod
    def _validate_request(request: Any) -> Tuple[int, str, Dict[str, Any]]:
        if not isinstance(request, dict):
            raise ProtocolError("invalid_frame", "Request must be a JSON object")
        unknown = set(request) - {"v", "id", "op", "args"}
        if unknown:
            field = sorted(unknown)[0]
            raise ProtocolError("invalid_argument", "Unknown envelope field", path=field)

        version = request.get("v")
        if isinstance(version, bool) or not isinstance(version, int):
            raise ProtocolError("invalid_argument", "v must be an integer", path="v")
        if version != PROTOCOL_VERSION:
            raise ProtocolError(
                "unsupported_version",
                f"Protocol version {version} is not supported",
                details={"supported": [PROTOCOL_VERSION]},
            )

        request_id = request.get("id")
        if isinstance(request_id, bool) or not isinstance(request_id, int) or not 1 <= request_id <= MAX_REQUEST_ID:
            raise ProtocolError(
                "invalid_argument",
                f"id must be an integer between 1 and {MAX_REQUEST_ID}",
                path="id",
            )
        operation = request.get("op")
        if not isinstance(operation, str) or not operation:
            raise ProtocolError("invalid_argument", "op must be a non-empty string", path="op")
        args = request.get("args")
        if not isinstance(args, dict):
            raise ProtocolError("invalid_argument", "args must be an object", path="args")
        return request_id, operation, args

    def dispatch(self, request: Any) -> Dict[str, Any]:
        request_id: Optional[int] = None
        try:
            request_id, operation_name, args = self._validate_request(request)
            if operation_name == "hello":
                if args:
                    field = sorted(args)[0]
                    raise ProtocolError("invalid_argument", "hello accepts no arguments", path=f"args.{field}")
                self.session.hello_complete = True
                data: Mapping[str, Any] = {
                    "protocol": PROTOCOL_VERSION,
                    "capabilities": self.registry.capabilities(),
                }
            else:
                if not self.session.hello_complete:
                    raise ProtocolError("operation_failed", "hello must be called first")
                operation = self.registry.get(operation_name)
                if operation is None:
                    raise ProtocolError("unknown_operation", f"Unknown operation: {operation_name}")
                data = operation.handler(args, self.session)
                if not isinstance(data, Mapping):
                    raise TypeError(f"handler {operation_name} did not return an object")
            return {"v": PROTOCOL_VERSION, "id": request_id, "ok": True, "data": dict(data)}
        except ProtocolError as error:
            if request_id is None and isinstance(request, dict):
                candidate = request.get("id")
                if isinstance(candidate, int) and not isinstance(candidate, bool) and 1 <= candidate <= MAX_REQUEST_ID:
                    request_id = candidate
            return {"v": PROTOCOL_VERSION, "id": request_id, "ok": False, "error": error.as_dict()}
        except Exception:
            self.logger.exception("Unhandled FCP operation failure")
            return {
                "v": PROTOCOL_VERSION,
                "id": request_id,
                "ok": False,
                "error": {"code": "internal_error", "message": "Internal server error"},
            }

    def frame_error(self, reason: str) -> bytes:
        messages = {
            "frame_too_large": f"Frame exceeds {MAX_FRAME_BYTES} bytes",
            "invalid_utf8": "Frame is not valid UTF-8",
            "invalid_json": "Frame is not valid JSON",
        }
        code = "invalid_json" if reason == "invalid_json" else "invalid_frame"
        return encode_message({
            "v": PROTOCOL_VERSION,
            "id": None,
            "ok": False,
            "error": {"code": code, "message": messages.get(reason, "Invalid frame")},
        })

    def handle_frame(self, frame: bytes) -> bytes:
        try:
            request = decode_frame(frame)
        except ValueError as error:
            return self.frame_error(str(error))
        return encode_message(self.dispatch(request))
