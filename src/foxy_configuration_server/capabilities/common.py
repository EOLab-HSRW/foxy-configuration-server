"""Boundary helpers shared by capability providers."""
from __future__ import annotations
from typing import Callable, TypeVar
from foxy_configuration_server.backends.errors import BackendError
from foxy_configuration_server.fcp.errors import ProtocolError

T = TypeVar("T")


def backend_call(function: Callable[[], T]) -> T:
    try:
        return function()
    except BackendError as error:
        allowed = {"conflict", "timeout", "not_found", "not_supported", "busy", "unauthorized", "operation_failed"}
        code = error.kind if error.kind in allowed else "operation_failed"
        raise ProtocolError(code, error.message, details=error.details) from error
