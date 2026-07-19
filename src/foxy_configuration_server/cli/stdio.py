#!/usr/bin/env python3
"""SSH-friendly stdio composition root for FCP."""
from __future__ import annotations
import argparse
import os
from foxy_configuration_server.runtime import build_product, parse_capabilities
from foxy_configuration_server.transports import serve_stdio


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve one FCP session over stdin/stdout")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--capabilities", default=os.environ.get("FCP_CAPABILITIES", ""))
    args = parser.parse_args()
    application = build_product(mock=args.mock, capability_allowlist=parse_capabilities(args.capabilities)).application()
    serve_stdio(application, principal=os.environ.get("FCP_PRINCIPAL"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
