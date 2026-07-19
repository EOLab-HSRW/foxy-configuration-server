"""Backend failures independent from FCP wire errors."""
from __future__ import annotations
from typing import Any, Dict, Optional


class BackendError(Exception):
    def __init__(self, kind: str, message: str, *, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.details = details
