"""device/1 capability provider."""
from __future__ import annotations
from typing import Dict, Any
from foxy_configuration_server.backends.interfaces import DeviceBackend
from foxy_configuration_server.fcp import OperationRegistry, Session
from .common import backend_call
from .validation import require_empty

CAPABILITY = "device/1"


def install(registry: OperationRegistry, backend: DeviceBackend) -> None:
    def device_get(args: Dict[str, Any], _session: Session):
        require_empty(args)
        info = backend_call(backend.get)
        return {
            "model": info.model,
            "serial": info.serial,
            "software_version": info.software_version,
            "uptime_seconds": info.uptime_seconds,
        }
    registry.register_capability(CAPABILITY, {"device.get": device_get})
