"""Product composition. This is the only place that selects robot capabilities."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, FrozenSet, Optional
from foxy_configuration_server.backends import BackendBundle
from foxy_configuration_server.capabilities import config, device, system, wifi
from foxy_configuration_server.fcp import FCPApplication, OperationRegistry, SessionContext

CapabilityPredicate = Callable[[SessionContext, str], bool]


def allow_all(_context: SessionContext, _capability: str) -> bool:
    return True


@dataclass(frozen=True)
class Product:
    backends: BackendBundle
    capability_allowed: CapabilityPredicate = allow_all

    def registry_for(self, context: SessionContext) -> OperationRegistry:
        registry = OperationRegistry()
        if self.backends.device is not None and self.capability_allowed(context, device.CAPABILITY):
            device.install(registry, self.backends.device)
        if self.backends.config is not None and self.capability_allowed(context, config.CAPABILITY):
            config.install(registry, self.backends.config)
        if self.backends.wifi is not None and self.capability_allowed(context, wifi.CAPABILITY):
            wifi.install(registry, self.backends.wifi)
        if self.backends.reboot is not None and self.capability_allowed(context, system.REBOOT_CAPABILITY):
            system.install_reboot(registry, self.backends.reboot)
        return registry

    def application(self) -> FCPApplication:
        return FCPApplication(self.registry_for)
