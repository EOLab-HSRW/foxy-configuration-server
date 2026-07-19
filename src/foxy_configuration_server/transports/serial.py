"""FCP over a serial or USB CDC-ACM character device."""
from __future__ import annotations
import errno
import os
import select
import termios
import time
from threading import Event
from typing import Optional
from foxy_configuration_server.fcp import FCPApplication, SessionContext
from .base import FrameConnection, FrameEvent, serve_connection
from .framing import LineFramer


def configure_serial(fd: int, baud: int = termios.B115200) -> None:
    attributes = termios.tcgetattr(fd)
    attributes[0] = 0
    attributes[1] = 0
    attributes[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    attributes[3] = 0
    attributes[4] = baud
    attributes[5] = baud
    attributes[6][termios.VMIN] = 1
    attributes[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, attributes)
    termios.tcflush(fd, termios.TCIOFLUSH)


class SerialConnection(FrameConnection):
    def __init__(self, fd: int, stop: Event) -> None:
        self.fd = fd
        self.stop = stop
        self.framer = LineFramer()

    def read_event(self) -> Optional[FrameEvent]:
        while not self.stop.is_set():
            event = self.framer.pop()
            if event is not None:
                return event
            readable, _, _ = select.select([self.fd], [], [], 0.5)
            if not readable:
                continue
            chunk = os.read(self.fd, 4096)
            if not chunk:
                return None
            self.framer.feed(chunk)
        return None

    def write_frame(self, frame: bytes) -> None:
        view = memoryview(frame + b"\n")
        while view:
            written = os.write(self.fd, view)
            view = view[written:]

    def close(self) -> None:
        try:
            os.close(self.fd)
        except OSError:
            pass


def serve_serial(application: FCPApplication, device: str, stop: Event) -> None:
    while not stop.is_set():
        try:
            fd = os.open(device, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            configure_serial(fd)
            serve_connection(
                application,
                SerialConnection(fd, stop),
                SessionContext(transport="serial", peer=device, principal="physical-usb"),
            )
        except FileNotFoundError:
            time.sleep(1)
        except OSError as error:
            if error.errno not in {errno.EIO, errno.ENODEV, errno.ENOENT}:
                print(f"FCP serial error: {error}", file=os.sys.stderr)
            time.sleep(0.5)
