"""System action capability providers."""
from __future__ import annotations
from typing import Any, Dict
from foxy_configuration_server.backends.interfaces import RebootBackend
from foxy_configuration_server.fcp import OperationRegistry, Session
from .common import backend_call
from .validation import require_empty

REBOOT_CAPABILITY = "system.reboot/1"
SHUTDOWN_CAPABILITY = "system.shutdown/1"


def install_reboot(registry: OperationRegistry, backend: RebootBackend) -> None:
    def system_reboot(args: Dict[str, Any], _session: Session):
        require_empty(args)
        result = backend_call(backend.reboot)
        return {"accepted": result.accepted, "delay_seconds": result.delay_seconds}
    registry.register_capability(REBOOT_CAPABILITY, {"system.reboot": system_reboot})

# system.shutdown is intentionally not registered until a real backend exists.
