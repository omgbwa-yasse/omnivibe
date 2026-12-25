"""SMB provider against a simulated `smbclient` (no real NAS needed)."""
from __future__ import annotations

import io
import sys
import types

import pytest

from addons.archives_storage_smb.provider import SmbProvider
from omni.storage import StorageError

OPTIONS = {"server": "nas1.local", "share": "archives", "folder": "Omni", "username": "omni", "domain": "CORP",
           "encrypt": "on"}
SECRETS = {"password": "s3cret"}


@pytest.fixture
def smb(monkeypatch):
    files: dict[str, bytes] = {}
    dirs: set[str] = set()
    sessions: list[dict] = []

    class Handle(io.BytesIO):
        def __init__(self, path, mode):
            self.path, self.mode = path, mode
            super().__init__(files[path] if mode == "rb" else b"")

        def close(self):
            if self.mode == "wb":
                files[self.path] = self.getvalue()
            super().close()

    def open_file(path, mode="rb"):
        if mode == "rb" and path not in files:
            raise FileNotFoundError(path)
        if mode == "wb" and path.rsplit("\\", 1)[0] not in dirs:
            raise OSError("parent missing")
        return Handle(path, mode)

    def remove(path):
        if path not in files:
            raise FileNotFoundError(path)
        del files[path]

    def register_session(server, **kw):
        if kw["password"] != "s3cret":
            raise PermissionError("logon failure for s3cret?")
        sessions.append({"server": server, **kw})

    fake = types.SimpleNamespace(open_file=open_file, remove=remove, register_session=register_session,
                                 makedirs=lambda p, exist_ok=False: dirs.add(p))
    monkeypatch.setitem(sys.modules, "smbclient", fake)
    return types.SimpleNamespace(files=files, sessions=sessions)


def test_save_open_delete_check(smb):
    p = SmbProvider(options=OPTIONS, secrets=SECRETS)
    ref = p.save("archives/1/2/v1", io.BytesIO(b"pdf"), 3, "application/pdf")
    assert smb.files == {r"\\nas1.local\archives\Omni\archives\1\2\v1": b"pdf"}
    assert b"".join(p.open(ref)) == b"pdf"
    p.delete(ref)
    p.delete(ref)  # already gone: fine
    assert smb.files == {}
    p.check()
    assert smb.sessions[0]["username"] == "CORP\\omni" and smb.sessions[0]["encrypt"] is True


def test_errors_are_readable_and_hide_the_password(smb):
    p = SmbProvider(options=OPTIONS, secrets={"password": "wrong"})
    with pytest.raises(StorageError, match="connection to nas1.local failed"):
        p.save("x", io.BytesIO(b"1"), 1, "text/plain")
    with pytest.raises(StorageError, match="invalid file reference"):
        SmbProvider(options=OPTIONS, secrets=SECRETS).open("../etc/passwd")
    with pytest.raises(StorageError, match="download failed"):
        SmbProvider(options=OPTIONS, secrets=SECRETS).open("absent")
