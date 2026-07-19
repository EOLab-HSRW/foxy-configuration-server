"""Independent in-memory backends used by tests and local development."""
from __future__ import annotations
from typing import Any, Dict, List, Optional
import threading
from .errors import BackendError
from .models import (
    ConfigPatchResult, ConfigSnapshot, DeviceInfo, RebootResult, RobotConfiguration,
    WifiConnectResult, WifiConnection, WifiDisconnectResult, WifiForgetResult,
    WifiNetwork, WifiProfile, WifiScanResult, WifiStatus,
)


class MockDeviceBackend:
    def __init__(self, software_version: str = "0.5.0") -> None:
        self.software_version = software_version

    def get(self) -> DeviceInfo:
        return DeviceInfo("foxy-mock-robot", "FCP-MOCK-0001", self.software_version, 123)


class MockConfigBackend:
    def __init__(self) -> None:
        self.hostname = "foxy-mock"
        self.domain_id = 0
        self.revision = 1
        self._lock = threading.RLock()

    def get(self) -> ConfigSnapshot:
        with self._lock:
            return ConfigSnapshot(self.revision, RobotConfiguration(self.hostname, self.domain_id))

    def patch(self, values: Dict[str, Any], if_revision: Optional[int]) -> ConfigPatchResult:
        with self._lock:
            if if_revision is not None and if_revision != self.revision:
                raise BackendError("conflict", "Configuration changed since it was read", details={"current_revision": self.revision})
            changed: List[str] = []
            if "hostname" in values and values["hostname"] != self.hostname:
                self.hostname = values["hostname"]
                changed.append("hostname")
            if "ros_domain_id" in values and values["ros_domain_id"] != self.domain_id:
                self.domain_id = values["ros_domain_id"]
                changed.append("ros_domain_id")
            if changed:
                self.revision += 1
            return ConfigPatchResult(self.revision, changed, "ros_domain_id" in changed, [])


class MockWifiBackend:
    def __init__(self) -> None:
        self.connected: Optional[WifiConnection] = None
        self.saved: List[WifiProfile] = []
        self._lock = threading.RLock()

    def scan(self) -> WifiScanResult:
        with self._lock:
            return WifiScanResult([
                WifiNetwork("FoxyLab", "wpa2", 91),
                WifiNetwork("Guest", "open", 52),
            ])

    def get(self) -> WifiStatus:
        with self._lock:
            return WifiStatus("connected" if self.connected else "disconnected", self.connected, list(self.saved))

    def connect(self, *, ssid: str, password: Optional[str], hidden: bool, autoconnect: bool) -> WifiConnectResult:
        with self._lock:
            del hidden
            if ssid == "FoxyLab" and not password:
                raise BackendError("operation_failed", "Wi-Fi connection failed", details={"reason": "authentication_failed"})
            profile = next((item for item in self.saved if item.ssid == ssid), None)
            if profile is None:
                profile = WifiProfile(f"mock-{len(self.saved) + 1}", ssid, autoconnect)
                self.saved.append(profile)
            elif profile.autoconnect != autoconnect:
                self.saved = [WifiProfile(item.id, item.ssid, autoconnect if item.id == profile.id else item.autoconnect) for item in self.saved]
            self.connected = WifiConnection(ssid, "192.0.2.10")
            return WifiConnectResult("connected", ssid, "192.0.2.10", True)

    def disconnect(self) -> WifiDisconnectResult:
        with self._lock:
            self.connected = None
            return WifiDisconnectResult("disconnected")

    def forget(self, profile_id: str) -> WifiForgetResult:
        with self._lock:
            before = len(self.saved)
            self.saved = [profile for profile in self.saved if profile.id != profile_id]
            if len(self.saved) == before:
                raise BackendError("not_found", "Wi-Fi profile was not found")
            return WifiForgetResult(True)


class MockRebootBackend:
    def __init__(self) -> None:
        self.requested = False

    def reboot(self) -> RebootResult:
        self.requested = True
        return RebootResult(True, 0)
