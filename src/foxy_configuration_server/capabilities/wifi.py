"""wifi/1 capability provider."""
from __future__ import annotations
from typing import Any, Dict, Optional
from foxy_configuration_server.backends.interfaces import WifiBackend
from foxy_configuration_server.fcp import OperationRegistry, Session
from .common import backend_call
from .validation import boolean, expect_keys, require_empty, string

CAPABILITY = "wifi/1"


def _connection_data(connection):
    if connection is None:
        return None
    data = {"ssid": connection.ssid}
    if connection.ipv4 is not None:
        data["ipv4"] = connection.ipv4
    return data


def install(registry: OperationRegistry, backend: WifiBackend) -> None:
    def wifi_scan(args: Dict[str, Any], _session: Session):
        require_empty(args)
        result = backend_call(backend.scan)
        return {"networks": [
            {"ssid": item.ssid, "security": item.security, "signal": item.signal}
            for item in result.networks
        ]}

    def wifi_get(args: Dict[str, Any], _session: Session):
        require_empty(args)
        status = backend_call(backend.get)
        return {
            "state": status.state,
            "connection": _connection_data(status.connection),
            "saved": [
                {"id": item.id, "ssid": item.ssid, "autoconnect": item.autoconnect}
                for item in status.saved
            ],
        }

    def wifi_connect(args: Dict[str, Any], _session: Session):
        expect_keys(args, {"ssid", "password", "hidden", "autoconnect"})
        ssid = string(args.get("ssid"), "args.ssid", maximum=32)
        raw_password = args.get("password")
        password: Optional[str] = None if raw_password in {None, ""} else string(raw_password, "args.password", maximum=128)
        hidden = boolean(args.get("hidden", False), "args.hidden")
        autoconnect = boolean(args.get("autoconnect", True), "args.autoconnect")
        result = backend_call(lambda: backend.connect(ssid=ssid, password=password, hidden=hidden, autoconnect=autoconnect))
        data = {"state": result.state, "ssid": result.ssid, "saved": result.saved}
        if result.ipv4 is not None:
            data["ipv4"] = result.ipv4
        return data

    def wifi_disconnect(args: Dict[str, Any], _session: Session):
        require_empty(args)
        result = backend_call(backend.disconnect)
        return {"state": result.state}

    def wifi_forget(args: Dict[str, Any], _session: Session):
        expect_keys(args, {"id"})
        profile_id = string(args.get("id"), "args.id", maximum=128)
        result = backend_call(lambda: backend.forget(profile_id))
        return {"removed": result.removed}

    registry.register_capability(CAPABILITY, {
        "wifi.scan": wifi_scan, "wifi.get": wifi_get, "wifi.connect": wifi_connect,
        "wifi.disconnect": wifi_disconnect, "wifi.forget": wifi_forget,
    })
