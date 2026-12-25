"""NAS or network share over SMB 2/3 (Synology, QNAP, TrueNAS, Asustor, Windows Server…).

Settings: server (name or IP), share, optional folder inside the share, account, optional domain.
SMB 3 encryption is requested when `encrypt` is set (recommended outside a trusted LAN).
Library: `smbprotocol` (its `smbclient` module); sessions are cached per server and account.
"""
from __future__ import annotations

import ntpath
from typing import ClassVar

from omni.storage import FieldSpec, StorageError, StorageProvider

CHUNK = 256 * 1024


def _client():
    try:
        import smbclient
    except ImportError as e:  # pragma: no cover - depends on the server
        raise StorageError("SMB: the Python library “smbprotocol” is not installed on the server.") from e
    return smbclient


class SmbProvider(StorageProvider):
    name = "smb"
    label = "NAS / partage réseau (SMB)"
    fields: ClassVar[list[FieldSpec]] = [
        FieldSpec("server"),
        FieldSpec("share"),
        FieldSpec("folder", required=False, default="Omni"),
        FieldSpec("username"),
        FieldSpec("password", secret=True, kind="password"),
        FieldSpec("domain", required=False),
        FieldSpec("port", required=False, kind="number", default="445"),
        FieldSpec("encrypt", required=False, kind="checkbox"),
    ]

    # ── paths and session ───────────────────────────────────────────────────────────────
    def _root(self) -> str:
        server, share = self.opt("server").strip("\\/"), self.opt("share").strip("\\/")
        if not server or not share:
            raise StorageError("SMB: give the server and the share.")
        root = f"\\\\{server}\\{share}"
        folder = self.opt("folder").strip("\\/").replace("/", "\\")
        return f"{root}\\{folder}" if folder else root

    def _path(self, ref: str) -> str:
        parts = [p for p in ref.replace("\\", "/").split("/") if p]
        if not parts or any(p in (".", "..") for p in parts):
            raise StorageError("SMB: invalid file reference.")
        return self._root() + "\\" + "\\".join(parts)

    def _kw(self) -> dict:
        user = self.opt("username")
        if self.opt("domain") and "\\" not in user and "@" not in user:
            user = f"{self.opt('domain')}\\{user}"
        return {"username": user, "password": self.secret("password"),
                "port": int(self.opt("port") or 445),
                "encrypt": str(self.options.get("encrypt", "")).lower() in ("1", "true", "on", "yes")}

    def _session(self):
        smb = _client()
        kw = self._kw()
        try:
            smb.register_session(self.opt("server"), username=kw["username"], password=kw["password"],
                                 port=kw["port"], encrypt=kw["encrypt"] or None)
        except Exception as e:  # noqa: BLE001 - smbprotocol raises many types; never leak the password
            raise StorageError(f"SMB: connection to {self.opt('server')} failed ({type(e).__name__}).") from e
        return smb

    def _fail(self, action: str, e: Exception) -> StorageError:
        reason = str(e)
        if self.secret("password"):
            reason = reason.replace(self.secret("password"), "***")
        reason = reason[:160]
        return StorageError(f"SMB: {action} failed — {type(e).__name__}: {reason}")

    # ── provider ─────────────────────────────────────────────────────────────────────────
    def save(self, key, data, size, mime_type):
        smb = self._session()
        path = self._path(key)
        try:
            smb.makedirs(ntpath.dirname(path), exist_ok=True)
            with smb.open_file(path, mode="wb") as fh:
                while chunk := data.read(CHUNK):
                    fh.write(chunk)
        except Exception as e:  # noqa: BLE001
            raise self._fail("upload", e) from e
        return key

    def open(self, ref):
        smb = self._session()
        try:
            fh = smb.open_file(self._path(ref), mode="rb")
        except Exception as e:  # noqa: BLE001
            raise self._fail("download", e) from e

        def chunks():
            with fh:
                while chunk := fh.read(CHUNK):
                    yield chunk
        return chunks()

    def delete(self, ref):
        smb = self._session()
        try:
            smb.remove(self._path(ref))
        except FileNotFoundError:
            return
        except Exception as e:  # noqa: BLE001
            if type(e).__name__ in ("SMBOSError",) and getattr(e, "errno", None) == 2:
                return
            raise self._fail("delete", e) from e
