#!/usr/bin/env python3
"""TCP/TLS composition root for network FCP sessions."""
from __future__ import annotations
import argparse
import os
import signal
from threading import Event
from foxy_configuration_server.runtime import build_product, parse_capabilities
from foxy_configuration_server.transports import create_mtls_context, is_loopback, serve_tcp


def split_listen(value: str):
    host, separator, port = value.rpartition(":")
    if not separator or not host:
        raise argparse.ArgumentTypeError("listen address must be HOST:PORT")
    try:
        number = int(port)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("port must be an integer") from exc
    if not 1 <= number <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return host, number


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve FCP over TCP with optional mutual TLS")
    parser.add_argument("--listen", default=os.environ.get("FCP_NETWORK_LISTEN", "127.0.0.1:7443"))
    parser.add_argument("--tls-cert", default=os.environ.get("FCP_TLS_CERT"))
    parser.add_argument("--tls-key", default=os.environ.get("FCP_TLS_KEY"))
    parser.add_argument("--client-ca", default=os.environ.get("FCP_CLIENT_CA"))
    parser.add_argument("--insecure-loopback", action="store_true", help="allow plaintext only on a loopback address")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--capabilities", default=os.environ.get("FCP_CAPABILITIES", ""))
    args = parser.parse_args()
    host, port = split_listen(args.listen)
    tls_values = [args.tls_cert, args.tls_key, args.client_ca]
    if any(tls_values) and not all(tls_values):
        parser.error("--tls-cert, --tls-key, and --client-ca must be provided together")
    tls_context = create_mtls_context(*tls_values) if all(tls_values) else None
    if tls_context is None and (not args.insecure_loopback or not is_loopback(host)):
        parser.error("plaintext TCP is allowed only with --insecure-loopback on a loopback address")

    application = build_product(mock=args.mock, capability_allowlist=parse_capabilities(args.capabilities)).application()
    stop = Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    serve_tcp(application, host, port, stop, tls_context=tls_context)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
