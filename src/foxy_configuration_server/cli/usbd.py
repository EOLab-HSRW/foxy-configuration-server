#!/usr/bin/env python3
"""USB/serial composition root for FCP."""
from __future__ import annotations
import argparse
import os
import signal
from threading import Event
from foxy_configuration_server.runtime import build_product, parse_capabilities
from foxy_configuration_server.transports import serve_serial


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve FCP over USB CDC-ACM or serial")
    parser.add_argument("--device", default=os.environ.get("FCP_USB_DEVICE", "/dev/ttyGS0"))
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--capabilities", default=os.environ.get("FCP_CAPABILITIES", ""), help="comma-separated advertised capability allowlist")
    args = parser.parse_args()
    application = build_product(mock=args.mock, capability_allowlist=parse_capabilities(args.capabilities)).application()
    stop = Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    serve_serial(application, args.device, stop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
