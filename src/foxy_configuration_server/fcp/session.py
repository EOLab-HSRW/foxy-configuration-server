"""Per-connection context and mutable FCP session state."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional


@dataclass(frozen=True)
class SessionContext:
    transport: str
    peer: Optional[str] = None
    principal: Optional[str] = None
    attributes: Mapping[str, Any] = field(default_factory=dict)


@dataclass
class Session:
    context: SessionContext
    hello_complete: bool = False
