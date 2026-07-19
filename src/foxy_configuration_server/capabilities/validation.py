"""Capability-owned request validation."""
from __future__ import annotations
import re
from typing import Any, Dict, Mapping, Set
from foxy_configuration_server.fcp.errors import ProtocolError

HOSTNAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def expect_keys(obj: Mapping[str, Any], allowed: Set[str], path: str = "args") -> None:
    unknown = set(obj) - allowed
    if unknown:
        field = sorted(unknown)[0]
        raise ProtocolError("invalid_argument", "Unknown argument", path=f"{path}.{field}")


def require_empty(args: Dict[str, Any]) -> None:
    if args:
        field = sorted(args)[0]
        raise ProtocolError("invalid_argument", "Operation accepts no arguments", path=f"args.{field}")


def boolean(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise ProtocolError("invalid_argument", "Value must be a boolean", path=path)
    return value


def string(value: Any, path: str, *, maximum: int = 256) -> str:
    if not isinstance(value, str) or not value or len(value.encode("utf-8")) > maximum:
        raise ProtocolError("invalid_argument", f"Value must be a non-empty string no longer than {maximum} UTF-8 bytes", path=path)
    return value


def hostname(value: Any, path: str) -> str:
    if not isinstance(value, str) or not HOSTNAME_RE.fullmatch(value):
        raise ProtocolError(
            "invalid_argument",
            "Hostname must contain 1-63 lowercase letters, digits, or hyphens and may not start or end with a hyphen",
            path=path,
        )
    return value


def ros_domain_id(value: Any, path: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 232:
        raise ProtocolError("invalid_argument", "ROS domain ID must be an integer between 0 and 232", path=path)
    return value
