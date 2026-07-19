"""config/1 capability provider."""
from __future__ import annotations
from typing import Any, Dict, Optional
from foxy_configuration_server.backends.interfaces import ConfigBackend
from foxy_configuration_server.fcp import OperationRegistry, ProtocolError, Session
from .common import backend_call
from .validation import expect_keys, hostname, require_empty, ros_domain_id

CAPABILITY = "config/1"


def install(registry: OperationRegistry, backend: ConfigBackend) -> None:
    def config_get(args: Dict[str, Any], _session: Session):
        require_empty(args)
        snapshot = backend_call(backend.get)
        return {
            "revision": snapshot.revision,
            "config": {
                "hostname": snapshot.config.hostname,
                "ros_domain_id": snapshot.config.ros_domain_id,
            },
        }

    def config_patch(args: Dict[str, Any], _session: Session):
        expect_keys(args, {"if_revision", "set"})
        values = args.get("set")
        if not isinstance(values, dict):
            raise ProtocolError("invalid_argument", "set must be an object", path="args.set")
        expect_keys(values, {"hostname", "ros_domain_id"}, path="args.set")
        if not values:
            raise ProtocolError("invalid_argument", "At least one configuration field is required", path="args.set")
        normalized: Dict[str, Any] = {}
        if "hostname" in values:
            normalized["hostname"] = hostname(values["hostname"], "args.set.hostname")
        if "ros_domain_id" in values:
            normalized["ros_domain_id"] = ros_domain_id(values["ros_domain_id"], "args.set.ros_domain_id")
        if_revision: Optional[int] = args.get("if_revision")
        if if_revision is not None and (isinstance(if_revision, bool) or not isinstance(if_revision, int) or if_revision < 0):
            raise ProtocolError("invalid_argument", "if_revision must be a non-negative integer", path="args.if_revision")
        result = backend_call(lambda: backend.patch(normalized, if_revision))
        return {
            "revision": result.revision,
            "changed": list(result.changed),
            "reboot_required": result.reboot_required,
            "services_restarted": list(result.services_restarted),
        }

    registry.register_capability(CAPABILITY, {"config.get": config_get, "config.patch": config_patch})
