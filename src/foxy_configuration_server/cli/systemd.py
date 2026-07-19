"""Install or remove systemd units for the active Python environment."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

SYSTEMD_DIR = Path("/etc/systemd/system")
CONFIG_DIR = Path("/etc/foxy")
ENV_FILE = CONFIG_DIR / "fcp-server.env"


def require_root() -> None:
    if os.geteuid() != 0:
        raise SystemExit("This command must run as root (use sudo).")


def run(*args: str, check: bool = True) -> None:
    subprocess.run(args, check=check)


def unit(name: str, module: str, description: str, extra_args: str = "") -> str:
    python = shutil.which("python3", path=str(Path(sys.executable).parent)) or sys.executable
    command = f"{python} -m {module} {extra_args}".rstrip()
    return f"""[Unit]
Description={description}
After=network.target

[Service]
Type=simple
EnvironmentFile=-{ENV_FILE}
ExecStart={command}
Restart=on-failure
RestartSec=2
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/etc/foxy /var/lib/fcp

[Install]
WantedBy=multi-user.target
"""


def install(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install FCP server systemd units")
    parser.add_argument("--usb-device", default="/dev/ttyGS0")
    parser.add_argument("--no-start", action="store_true")
    args = parser.parse_args(argv)
    require_root()

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    Path("/var/lib/fcp").mkdir(parents=True, exist_ok=True)
    if not ENV_FILE.exists():
        ENV_FILE.write_text(
            "# Comma-separated systemd units restarted after ROS_DOMAIN_ID changes.\n"
            "FCP_ROS_SERVICES=\n"
            "# FCP_ROBOT_MODEL=foxy-robot\n"
            "# FCP_USB_DEVICE=/dev/ttyGS0\n"
            "# FCP_CAPABILITIES=device/1,config/1,wifi/1,system.reboot/1\n"
            "# FCP_NETWORK_LISTEN=0.0.0.0:7443\n"
            "# FCP_TLS_CERT=/etc/foxy/tls/server.crt\n"
            "# FCP_TLS_KEY=/etc/foxy/tls/server.key\n"
            "# FCP_CLIENT_CA=/etc/foxy/tls/client-ca.crt\n",
            encoding="utf-8",
        )

    (SYSTEMD_DIR / "fcp-usbd.service").write_text(
        unit(
            "fcp-usbd.service",
            "foxy_configuration_server.cli.usbd",
            "Foxy Configuration Protocol over USB serial",
            f"--device {args.usb_device}",
        ),
        encoding="utf-8",
    )
    (SYSTEMD_DIR / "fcp-networkd.service").write_text(
        unit(
            "fcp-networkd.service",
            "foxy_configuration_server.cli.networkd",
            "Foxy Configuration Protocol network server",
        ),
        encoding="utf-8",
    )

    # ttyGS0 must be owned exclusively by FCP when the USB service is used.
    for getty in ("serial-getty@ttyGS0.service", "getty@ttyGS0.service"):
        run("systemctl", "disable", "--now", getty, check=False)
        run("systemctl", "mask", getty, check=False)

    run("systemctl", "daemon-reload")
    run("systemctl", "enable", "fcp-usbd.service")
    if not args.no_start:
        run("systemctl", "restart", "fcp-usbd.service")
    print("Installed fcp-usbd.service. fcp-networkd.service remains disabled until TLS is configured.")
    return 0


def uninstall(argv: list[str] | None = None) -> int:
    del argv
    require_root()
    for service in ("fcp-usbd.service", "fcp-networkd.service"):
        run("systemctl", "disable", "--now", service, check=False)
        try:
            (SYSTEMD_DIR / service).unlink()
        except FileNotFoundError:
            pass
    for getty in ("serial-getty@ttyGS0.service", "getty@ttyGS0.service"):
        run("systemctl", "unmask", getty, check=False)
    run("systemctl", "daemon-reload")
    print("Removed FCP systemd units. Configuration files were preserved.")
    return 0
