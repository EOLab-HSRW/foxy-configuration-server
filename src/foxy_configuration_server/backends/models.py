"""Transport- and protocol-independent domain values returned by backends."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class DeviceInfo:
    model: str
    serial: str
    software_version: str
    uptime_seconds: int


@dataclass(frozen=True)
class RobotConfiguration:
    hostname: str
    ros_domain_id: int


@dataclass(frozen=True)
class ConfigSnapshot:
    revision: int
    config: RobotConfiguration


@dataclass(frozen=True)
class ConfigPatchResult:
    revision: int
    changed: List[str]
    reboot_required: bool
    services_restarted: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class WifiNetwork:
    ssid: str
    security: str
    signal: int


@dataclass(frozen=True)
class WifiScanResult:
    networks: List[WifiNetwork]


@dataclass(frozen=True)
class WifiConnection:
    ssid: str
    ipv4: Optional[str] = None


@dataclass(frozen=True)
class WifiProfile:
    id: str
    ssid: str
    autoconnect: bool


@dataclass(frozen=True)
class WifiStatus:
    state: str
    connection: Optional[WifiConnection]
    saved: List[WifiProfile]


@dataclass(frozen=True)
class WifiConnectResult:
    state: str
    ssid: str
    ipv4: Optional[str]
    saved: bool


@dataclass(frozen=True)
class WifiDisconnectResult:
    state: str


@dataclass(frozen=True)
class WifiForgetResult:
    removed: bool


@dataclass(frozen=True)
class RebootResult:
    accepted: bool
    delay_seconds: int
