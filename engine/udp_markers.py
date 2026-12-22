from __future__ import annotations

import ipaddress
import os
import socket
import threading

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 1000


def env_host() -> str:
    return os.environ.get("TRIGGER_UDP_HOST", "").strip() or DEFAULT_HOST


def env_port() -> int:
    try:
        port = int(os.environ.get("TRIGGER_UDP_PORT", "").strip() or DEFAULT_PORT)
    except ValueError:
        return DEFAULT_PORT
    return port if 1 <= port <= 65535 else DEFAULT_PORT


def is_address(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).version == 4
    except ValueError:
        return False


class UdpMarkers:

    def __init__(self):
        self.enabled = True
        self.host = env_host()
        self.port = env_port()
        self.error: str | None = None
        self._address: tuple[str, int] | None = None
        self._lock = threading.Lock()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if is_address(self.host):
            self._resolve()

    @property
    def target(self) -> str:
        return f"{self.host}:{self.port}" if self.enabled else ""

    def configure(self, enabled: bool, host: str, port: int) -> bool:
        with self._lock:
            self.enabled, self.host, self.port = bool(enabled), str(host), int(port)
            self.error, self._address = None, None
            if self.enabled:
                self._resolve()
            return self.error is None

    def _resolve(self) -> None:
        try:
            found = socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_DGRAM)
            self._address = found[0][4]
            self.error = None
        except (OSError, IndexError, UnicodeError) as exc:
            self._address = None
            self.error = f"{self.host}: {exc}"

    def send(self, value) -> tuple[bool, str | None]:
        if not self.enabled:
            return True, None
        address = self._address
        if address is None:
            return False, self.error or "no address"
        try:
            self._sock.sendto(str(value).encode("utf-8"), address)
            return True, None
        except OSError as exc:
            return False, str(exc)

    def status(self) -> dict:
        return {"enabled": self.enabled, "host": self.host, "port": self.port, "target": self.target,
                "error": self.error}


udp_markers = UdpMarkers()
