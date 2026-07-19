"""FCP over TCP, optionally protected by mutual TLS."""
from __future__ import annotations
import ipaddress
import socket
import socketserver
import ssl
from threading import Event
from typing import Any, Dict, Optional, Tuple
from foxy_configuration_server.fcp import FCPApplication, SessionContext
from .base import FrameConnection, FrameEvent, serve_connection
from .framing import LineFramer


class SocketConnection(FrameConnection):
    def __init__(self, sock: socket.socket) -> None:
        self.sock = sock
        self.framer = LineFramer()

    def read_event(self) -> Optional[FrameEvent]:
        while True:
            event = self.framer.pop()
            if event is not None:
                return event
            chunk = self.sock.recv(4096)
            if not chunk:
                return None
            self.framer.feed(chunk)

    def write_frame(self, frame: bytes) -> None:
        self.sock.sendall(frame + b"\n")

    def close(self) -> None:
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


def principal_from_certificate(certificate: Optional[Dict[str, Any]]) -> Optional[str]:
    if not certificate:
        return None
    for relative_name in certificate.get("subject", ()):
        for key, value in relative_name:
            if key == "commonName":
                return str(value)
    return None


class _ThreadingServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: Tuple[str, int], application: FCPApplication, tls: Optional[ssl.SSLContext]) -> None:
        self.application = application
        self.tls = tls
        super().__init__(address, _Handler)

    def get_request(self):
        sock, address = super().get_request()
        if self.tls is not None:
            try:
                sock = self.tls.wrap_socket(sock, server_side=True)
            except Exception:
                sock.close()
                raise
        return sock, address


class _Handler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        certificate = self.request.getpeercert() if isinstance(self.request, ssl.SSLSocket) else None
        principal = principal_from_certificate(certificate)
        context = SessionContext(
            transport="tls" if certificate is not None else "tcp",
            peer=f"{self.client_address[0]}:{self.client_address[1]}",
            principal=principal,
            attributes={"authenticated": certificate is not None},
        )
        serve_connection(self.server.application, SocketConnection(self.request), context)  # type: ignore[attr-defined]


def create_mtls_context(certfile: str, keyfile: str, client_ca: str) -> ssl.SSLContext:
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(certfile=certfile, keyfile=keyfile)
    context.load_verify_locations(cafile=client_ca)
    context.verify_mode = ssl.CERT_REQUIRED
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def is_loopback(host: str) -> bool:
    if host in {"localhost", "ip6-localhost"}:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def create_tcp_server(
    application: FCPApplication,
    host: str,
    port: int,
    tls_context: Optional[ssl.SSLContext] = None,
) -> socketserver.TCPServer:
    return _ThreadingServer((host, port), application, tls_context)


def serve_tcp(
    application: FCPApplication,
    host: str,
    port: int,
    stop: Event,
    tls_context: Optional[ssl.SSLContext] = None,
) -> None:
    with create_tcp_server(application, host, port, tls_context) as server:
        server.timeout = 0.5
        while not stop.is_set():
            server.handle_request()
