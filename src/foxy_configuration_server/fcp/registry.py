"""Capability and operation registry used by an FCP session."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional
from .session import Session

OperationHandler = Callable[[Dict[str, Any], Session], Mapping[str, Any]]


@dataclass(frozen=True)
class Operation:
    name: str
    capability: str
    handler: OperationHandler


class OperationRegistry:
    """A registry where every non-core operation belongs to an advertised capability."""

    def __init__(self) -> None:
        self._operations: Dict[str, Operation] = {}
        self._capabilities: List[str] = []
        self._frozen = False

    def register_capability(
        self,
        identifier: str,
        operations: Mapping[str, OperationHandler],
    ) -> None:
        if self._frozen:
            raise RuntimeError("registry is frozen")
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("capability identifier must be a non-empty string")
        if identifier in self._capabilities:
            raise ValueError(f"capability already registered: {identifier}")
        if not operations:
            raise ValueError("a capability must register at least one operation")

        for name, handler in operations.items():
            if not isinstance(name, str) or not name:
                raise ValueError("operation name must be a non-empty string")
            if name == "hello":
                raise ValueError("hello is reserved by the FCP core")
            if not callable(handler):
                raise ValueError(f"operation handler is not callable: {name}")
            if name in self._operations:
                raise ValueError(f"operation already registered: {name}")

        for name, handler in operations.items():
            self._operations[name] = Operation(name, identifier, handler)
        self._capabilities.append(identifier)

    def freeze(self) -> "OperationRegistry":
        self._frozen = True
        return self

    def get(self, name: str) -> Optional[Operation]:
        return self._operations.get(name)

    def capabilities(self) -> List[str]:
        return list(self._capabilities)
