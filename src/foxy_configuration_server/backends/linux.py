"""Linux implementations of independent capability backends."""
from __future__ import annotations
import shutil
import socket
import time
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from .common import CommandRunner, atomic_write
from .errors import BackendError
from .models import (
    ConfigPatchResult, ConfigSnapshot, DeviceInfo, RebootResult, RobotConfiguration,
    WifiConnectResult, WifiConnection, WifiDisconnectResult, WifiForgetResult,
    WifiNetwork, WifiProfile, WifiScanResult, WifiStatus,
)


class LinuxDeviceBackend:
    def __init__(self, model: str, software_version: str) -> None:
        self.model = model
        self.software_version = software_version

    @staticmethod
    def _read_first(paths: Iterable[Path]) -> Optional[str]:
        for path in paths:
            try:
                value = path.read_text(encoding="utf-8", errors="replace").replace("\x00", "").strip()
                if value:
                    return value
            except OSError:
                continue
        return None

    def get(self) -> DeviceInfo:
        serial = self._read_first([
            Path("/proc/device-tree/serial-number"),
            Path("/sys/firmware/devicetree/base/serial-number"),
            Path("/etc/machine-id"),
        ]) or "unknown"
        try:
            uptime = int(float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0]))
        except (OSError, ValueError, IndexError):
            uptime = 0
        return DeviceInfo(self.model, serial, self.software_version, uptime)


class LinuxConfigBackend:
    def __init__(
        self,
        ros_env_file: Path,
        revision_file: Path,
        ros_services: Sequence[str],
        runner: Optional[CommandRunner] = None,
    ) -> None:
        self.ros_env_file = ros_env_file
        self.revision_file = revision_file
        self.ros_services = [service for service in ros_services if service]
        self.runner = runner or CommandRunner()
        self._lock = threading.RLock()

    def _revision(self) -> int:
        try:
            return int(self.revision_file.read_text(encoding="utf-8").strip())
        except (FileNotFoundError, ValueError):
            return 0

    def _set_revision(self, revision: int) -> None:
        atomic_write(self.revision_file, f"{revision}\n")

    @staticmethod
    def _hostname() -> str:
        return socket.gethostname()

    def _ros_domain_id(self) -> int:
        try:
            for raw_line in self.ros_env_file.read_text(encoding="utf-8").splitlines():
                key, separator, value = raw_line.partition("=")
                if separator and key.strip() == "ROS_DOMAIN_ID":
                    return int(value.strip())
        except (FileNotFoundError, ValueError):
            pass
        return 0

    def get(self) -> ConfigSnapshot:
        with self._lock:
            return ConfigSnapshot(
                revision=self._revision(),
                config=RobotConfiguration(self._hostname(), self._ros_domain_id()),
            )

    def patch(self, values: Dict[str, Any], if_revision: Optional[int]) -> ConfigPatchResult:
        with self._lock:
            current_revision = self._revision()
            if if_revision is not None and if_revision != current_revision:
                raise BackendError(
                    "conflict", "Configuration changed since it was read",
                    details={"current_revision": current_revision},
                )
            changed: List[str] = []
            services_restarted: List[str] = []
            reboot_required = False

            hostname = values.get("hostname")
            if hostname is not None and hostname != self._hostname():
                self.runner.run(["hostnamectl", "set-hostname", hostname])
                changed.append("hostname")

            domain_id = values.get("ros_domain_id")
            if domain_id is not None and domain_id != self._ros_domain_id():
                atomic_write(self.ros_env_file, f"ROS_DOMAIN_ID={domain_id}\n")
                changed.append("ros_domain_id")
                if self.ros_services:
                    for service in self.ros_services:
                        self.runner.run(["systemctl", "restart", service], timeout=60)
                        services_restarted.append(service)
                else:
                    reboot_required = True

            revision = current_revision
            if changed:
                revision += 1
                self._set_revision(revision)
            return ConfigPatchResult(revision, changed, reboot_required, services_restarted)


class NetworkManagerWifiBackend:
    def __init__(self, runner: Optional[CommandRunner] = None) -> None:
        self.runner = runner or CommandRunner()
        self._lock = threading.RLock()

    @staticmethod
    def _split(line: str) -> List[str]:
        fields: List[str] = []
        current: List[str] = []
        escaped = False
        for character in line:
            if escaped:
                current.append(character)
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == ":":
                fields.append("".join(current))
                current = []
            else:
                current.append(character)
        if escaped:
            current.append("\\")
        fields.append("".join(current))
        return fields

    @staticmethod
    def _security_name(raw: str) -> str:
        value = raw.upper().strip()
        if not value or value == "--": return "open"
        if "WPA3" in value or "SAE" in value: return "wpa3"
        if "WPA2" in value: return "wpa2"
        if "WPA" in value: return "wpa"
        if "WEP" in value: return "wep"
        if "802.1X" in value or "ENTERPRISE" in value: return "enterprise"
        return "unknown"

    @staticmethod
    def _require_nmcli() -> None:
        if not shutil.which("nmcli"):
            raise BackendError("not_supported", "NetworkManager nmcli is not installed")

    def scan(self) -> WifiScanResult:
        with self._lock:
            self._require_nmcli()
            result = self.runner.run([
                "nmcli", "--terse", "--escape", "yes", "--fields", "SSID,SIGNAL,SECURITY",
                "device", "wifi", "list", "--rescan", "yes",
            ], timeout=45)
            strongest: Dict[Tuple[str, str], WifiNetwork] = {}
            for line in result.stdout.splitlines():
                fields = self._split(line)
                if len(fields) != 3 or not fields[0]:
                    continue
                ssid, signal_text, raw_security = fields
                try: signal = max(0, min(100, int(signal_text)))
                except ValueError: signal = 0
                security = self._security_name(raw_security)
                item = WifiNetwork(ssid, security, signal)
                key = (ssid, security)
                if key not in strongest or signal > strongest[key].signal:
                    strongest[key] = item
            return WifiScanResult(sorted(strongest.values(), key=lambda item: (-item.signal, item.ssid.lower())))

    def _wifi_device(self, connected_only: bool) -> Optional[str]:
        self._require_nmcli()
        result = self.runner.run([
            "nmcli", "--terse", "--escape", "yes", "--fields", "DEVICE,TYPE,STATE", "device", "status",
        ], check=False)
        if result.returncode != 0:
            return None
        fallback = None
        for line in result.stdout.splitlines():
            fields = self._split(line)
            if len(fields) != 3 or fields[1] != "wifi": continue
            if fields[2] == "connected": return fields[0]
            if fallback is None: fallback = fields[0]
        return None if connected_only else fallback

    def _active(self) -> Tuple[str, Optional[WifiConnection]]:
        device = self._wifi_device(True)
        if not device:
            return "disconnected", None
        result = self.runner.run([
            "nmcli", "--terse", "--escape", "yes", "--fields", "ACTIVE,SSID", "device", "wifi", "list",
        ], check=False)
        ssid = None
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                fields = self._split(line)
                if len(fields) == 2 and fields[0] == "yes":
                    ssid = fields[1]
                    break
        ip_result = self.runner.run(["nmcli", "--get-values", "IP4.ADDRESS", "device", "show", device], check=False)
        addresses = [line.strip() for line in ip_result.stdout.splitlines() if line.strip()] if ip_result.returncode == 0 else []
        ipv4 = addresses[0].split("/", 1)[0] if addresses else None
        return "connected", WifiConnection(ssid or "unknown", ipv4)

    def _saved(self) -> List[WifiProfile]:
        self._require_nmcli()
        result = self.runner.run([
            "nmcli", "--terse", "--escape", "yes", "--fields", "UUID,TYPE,NAME,AUTOCONNECT",
            "connection", "show",
        ], check=False)
        if result.returncode != 0: return []
        profiles: List[WifiProfile] = []
        for line in result.stdout.splitlines():
            fields = self._split(line)
            if len(fields) != 4 or fields[1] not in {"wifi", "802-11-wireless"}: continue
            uuid, _kind, name, autoconnect = fields
            ssid_result = self.runner.run([
                "nmcli", "--get-values", "802-11-wireless.ssid", "connection", "show", "uuid", uuid,
            ], check=False)
            ssid = ssid_result.stdout.strip() if ssid_result.returncode == 0 else ""
            profiles.append(WifiProfile(uuid, ssid or name, autoconnect.lower() == "yes"))
        return sorted(profiles, key=lambda item: item.ssid.lower())

    def get(self) -> WifiStatus:
        with self._lock:
            state, connection = self._active()
            return WifiStatus(state, connection, self._saved())

    def connect(self, *, ssid: str, password: Optional[str], hidden: bool, autoconnect: bool) -> WifiConnectResult:
        with self._lock:
            self._require_nmcli()
            command = ["nmcli", "device", "wifi", "connect", ssid]
            if password is not None: command.extend(["password", password])
            if hidden: command.extend(["hidden", "yes"])
            result = self.runner.run(command, timeout=35, check=False)
            if result.returncode != 0:
                detail = (result.stderr or result.stdout).strip().lower()
                reason = "unknown"
                if any(token in detail for token in ("secret", "password", "authentication")): reason = "authentication_failed"
                elif "not found" in detail or "no network" in detail: reason = "network_not_found"
                elif "timeout" in detail: reason = "connection_timeout"
                raise BackendError("operation_failed", "Wi-Fi connection failed", details={"reason": reason})
            profiles = [profile for profile in self._saved() if profile.ssid == ssid]
            if profiles:
                self.runner.run([
                    "nmcli", "connection", "modify", profiles[-1].id,
                    "connection.autoconnect", "yes" if autoconnect else "no",
                ], check=False)
            state, connection = self._active()
            if state != "connected" or not connection:
                raise BackendError(
                    "operation_failed", "Wi-Fi connection did not become active",
                    details={"reason": "address_configuration_failed"},
                )
            return WifiConnectResult(state, connection.ssid, connection.ipv4, True)

    def disconnect(self) -> WifiDisconnectResult:
        with self._lock:
            self._require_nmcli()
            device = self._wifi_device(True)
            if device:
                self.runner.run(["nmcli", "device", "disconnect", device], timeout=10)
            return WifiDisconnectResult("disconnected")

    def forget(self, profile_id: str) -> WifiForgetResult:
        with self._lock:
            known = {profile.id for profile in self._saved()}
            if profile_id not in known:
                raise BackendError("not_found", "Wi-Fi profile was not found")
            self.runner.run(["nmcli", "connection", "delete", "uuid", profile_id], timeout=10)
            return WifiForgetResult(True)


class SystemdRebootBackend:
    def __init__(self, runner: Optional[CommandRunner] = None, delay_seconds: int = 2) -> None:
        self.runner = runner or CommandRunner()
        self.delay_seconds = delay_seconds

    def reboot(self) -> RebootResult:
        systemd_run = shutil.which("systemd-run")
        systemctl = shutil.which("systemctl") or "/bin/systemctl"
        if not systemd_run:
            raise BackendError("not_supported", "systemd-run is required to schedule a reboot")
        unit = f"fcp-reboot-{int(time.time())}"
        self.runner.run([
            systemd_run, "--quiet", "--unit", unit, f"--on-active={self.delay_seconds}s", systemctl, "reboot",
        ], timeout=5)
        return RebootResult(True, self.delay_seconds)
