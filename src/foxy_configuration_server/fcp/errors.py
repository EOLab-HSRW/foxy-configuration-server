"""Errors defined by the FCP wire contract."""
from __future__ import annotations
from typing import Any, Dict, Optional


class ProtocolError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        path: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path
        self.details = details

    def as_dict(self) -> Dict[str, Any]:
        value: Dict[str, Any] = {"code": self.code, "message": self.message}
        if self.path is not None:
            value["path"] = self.path
        if self.details is not None:
            value["details"] = self.details
        return value
