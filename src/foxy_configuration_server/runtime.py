"""Runtime configuration shared by thin transport entry points."""
from __future__ import annotations
import os
import platform
import shutil
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import List, Optional, Set
from foxy_configuration_server.backends import (
    BackendBundle, LinuxConfigBackend, LinuxDeviceBackend, MockConfigBackend,
    MockDeviceBackend, MockRebootBackend, MockWifiBackend,
    NetworkManagerWifiBackend, SystemdRebootBackend,
)
from foxy_configuration_server.fcp import SessionContext
from foxy_configuration_server.product import Product


def software_version() -> str:
    try:
        return version("foxy-configuration-server")
    except PackageNotFoundError:
        from foxy_configuration_server import __version__
        return __version__


def parse_services(value: str) -> List[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_capabilities(value: str) -> Optional[Set[str]]:
    values = {item.strip() for item in value.split(",") if item.strip()}
    return values or None


def build_product(*, mock: bool = False, capability_allowlist: Optional[Set[str]] = None) -> Product:
    if mock:
        bundle = BackendBundle(
            device=MockDeviceBackend(software_version()), config=MockConfigBackend(),
            wifi=MockWifiBackend(), reboot=MockRebootBackend(),
        )
    else:
        config_backend = None
        if shutil.which("hostnamectl") and shutil.which("systemctl"):
            config_backend = LinuxConfigBackend(
                ros_env_file=Path(os.environ.get("FCP_ROS_ENV", "/etc/foxy/robot.env")),
                revision_file=Path(os.environ.get("FCP_REVISION_FILE", "/var/lib/fcp/config-revision")),
                ros_services=parse_services(os.environ.get("FCP_ROS_SERVICES", "")),
            )

        wifi_backend = NetworkManagerWifiBackend() if shutil.which("nmcli") else None
        reboot_backend = (
            SystemdRebootBackend()
            if shutil.which("systemd-run") and shutil.which("systemctl")
            else None
        )

        bundle = BackendBundle(
            device=LinuxDeviceBackend(
                os.environ.get("FCP_ROBOT_MODEL", platform.node() or "linux-robot"),
                software_version(),
            ),
            config=config_backend,
            wifi=wifi_backend,
            reboot=reboot_backend,
        )

    def policy(_context: SessionContext, capability: str) -> bool:
        return capability_allowlist is None or capability in capability_allowlist

    return Product(bundle, capability_allowed=policy)
