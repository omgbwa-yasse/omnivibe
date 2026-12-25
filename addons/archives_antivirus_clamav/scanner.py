"""ClamAV antivirus for archive uploads, through the clamd daemon (TCP, INSTREAM protocol).

Settings (environment or .env):
- OMNI_CLAMAV_HOST (required to enable scanning), OMNI_CLAMAV_PORT (default 3310)
- OMNI_CLAMAV_TIMEOUT seconds (default 30)
Without a reachable daemon, uploads are refused (fail closed) unless OMNI_SCAN_FAIL_OPEN=1.
"""
from __future__ import annotations

import os
import socket
import struct

from django.core.files.uploadedfile import UploadedFile

from modules.archives.files import Scanner, ScannerUnavailable

CHUNK = 64 * 1024


def _address() -> tuple[str, int, float]:
    return (os.environ.get("OMNI_CLAMAV_HOST", ""), int(os.environ.get("OMNI_CLAMAV_PORT", "3310")),
            float(os.environ.get("OMNI_CLAMAV_TIMEOUT", "30")))


def _connect() -> socket.socket:
    host, port, timeout = _address()
    try:
        return socket.create_connection((host, port), timeout=timeout)
    except OSError as e:
        raise ScannerUnavailable(f"clamd unreachable at {host}:{port}") from e


def _read_reply(sock: socket.socket) -> str:
    data = b""
    while not data.endswith(b"\0"):
        part = sock.recv(4096)
        if not part:
            break
        data += part
    return data.rstrip(b"\0").decode("utf-8", "replace")


def ping() -> bool:
    try:
        with _connect() as sock:
            sock.sendall(b"zPING\0")
            return _read_reply(sock) == "PONG"
    except (ScannerUnavailable, OSError):
        return False


def scan(upload: UploadedFile) -> str | None:
    """Return the virus name, or None when the file is clean."""
    try:
        with _connect() as sock:
            sock.sendall(b"zINSTREAM\0")
            upload.seek(0)
            for chunk in upload.chunks(CHUNK):
                sock.sendall(struct.pack("!L", len(chunk)) + chunk)
            sock.sendall(struct.pack("!L", 0))
            reply = _read_reply(sock)
    except OSError as e:
        raise ScannerUnavailable("clamd connection lost") from e
    # "stream: OK" | "stream: Eicar-Test-Signature FOUND" | "INSTREAM size limit exceeded. ERROR"
    if reply.endswith("OK"):
        return None
    if reply.endswith("FOUND"):
        return reply.removeprefix("stream:").removesuffix("FOUND").strip() or "unknown"
    raise ScannerUnavailable(f"clamd error: {reply[:100]}")


SCANNER = Scanner(name="clamav", scan=scan, ping=ping)
