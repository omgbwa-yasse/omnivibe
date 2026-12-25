"""ClamAV scanner against a simulated clamd (TCP, INSTREAM), with the EICAR test signature."""
from __future__ import annotations

import socket
import socketserver
import struct
import threading

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from addons.archives_antivirus_clamav import scanner
from modules.archives import files

EICAR = rb"X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"


class FakeClamd(socketserver.BaseRequestHandler):
    def handle(self):
        command = b""
        while not command.endswith(b"\0"):
            command += self.request.recv(1)
        if command == b"zPING\0":
            self.request.sendall(b"PONG\0")
            return
        data = b""
        while True:
            size = struct.unpack("!L", self._read(4))[0]
            if size == 0:
                break
            data += self._read(size)
        reply = b"stream: Eicar-Test-Signature FOUND\0" if EICAR in data else b"stream: OK\0"
        self.request.sendall(reply)

    def _read(self, n):
        buf = b""
        while len(buf) < n:
            buf += self.request.recv(n - len(buf))
        return buf


@pytest.fixture
def clamd(monkeypatch):
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), FakeClamd)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("OMNI_CLAMAV_HOST", "127.0.0.1")
    monkeypatch.setenv("OMNI_CLAMAV_PORT", str(server.server_address[1]))
    monkeypatch.setattr(files, "SCANNERS", [scanner.SCANNER])
    yield server
    server.shutdown()


def pdf(content: bytes = b"%PDF-1.4\n%%EOF\n") -> SimpleUploadedFile:
    return SimpleUploadedFile("doc.pdf", content)


def test_ping_and_clean_file(clamd):
    assert scanner.ping() is True
    assert files.check_upload(pdf()).mime_type == "application/pdf"


def test_eicar_is_refused(clamd):
    with pytest.raises(ValidationError) as e:
        files.check_upload(pdf(b"%PDF-1.4\n" + EICAR))
    assert "Eicar-Test-Signature" in str(e.value)


def test_unreachable_clamd_fails_closed(monkeypatch, settings):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free_port = s.getsockname()[1]
    monkeypatch.setenv("OMNI_CLAMAV_HOST", "127.0.0.1")
    monkeypatch.setenv("OMNI_CLAMAV_PORT", str(free_port))
    monkeypatch.setattr(files, "SCANNERS", [scanner.SCANNER])
    with pytest.raises(ValidationError) as e:
        files.check_upload(pdf())
    assert "antivirus" in str(e.value).lower()
    settings.OMNI_SCAN_FAIL_OPEN = True
    assert files.check_upload(pdf()).size > 0      # explicit fail-open setting


def test_checklist_shows_antivirus_state(clamd, db, monkeypatch):
    from modules.archives import selectors
    from omni.testing import EntityFactory
    monkeypatch.setattr(selectors, "SCANNERS", [scanner.SCANNER])
    checklist = selectors.checklist
    assert checklist(EntityFactory().id).antivirus is True
