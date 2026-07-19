"""Backend bundle and implementations."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from .interfaces import ConfigBackend, DeviceBackend, RebootBackend, WifiBackend


@dataclass(frozen=True)
class BackendBundle:
    device: Optional[DeviceBackend] = None
    config: Optional[ConfigBackend] = None
    wifi: Optional[WifiBackend] = None
    reboot: Optional[RebootBackend] = None

from .errors import BackendError
from .linux import LinuxConfigBackend, LinuxDeviceBackend, NetworkManagerWifiBackend, SystemdRebootBackend
from .mock import MockConfigBackend, MockDeviceBackend, MockRebootBackend, MockWifiBackend
from .models import *

__all__ = [
    "BackendBundle", "BackendError", "LinuxConfigBackend", "LinuxDeviceBackend",
    "NetworkManagerWifiBackend", "SystemdRebootBackend", "MockConfigBackend",
    "MockDeviceBackend", "MockRebootBackend", "MockWifiBackend",
]
