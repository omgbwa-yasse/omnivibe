"""Dropbox (Business or personal), through the Dropbox API v2.

Create an app (scoped access, `files.content.write` and `files.content.read`), then obtain a
long-lived **refresh token** once with the OAuth "offline" flow; Omni turns it into short-lived
access tokens.
"""
from __future__ import annotations

import json
from typing import ClassVar

from modules.archives.storage import FieldSpec, StorageError
from modules.archives.storage_http import HttpProvider

CONTENT = "https://content.dropboxapi.com/2"
API = "https://api.dropboxapi.com/2"


class DropboxProvider(HttpProvider):
    name = "dropbox"
    label = "Dropbox"
    fields: ClassVar[list[FieldSpec]] = [
        FieldSpec("app_key"),
        FieldSpec("app_secret", secret=True, kind="password"),
        FieldSpec("refresh_token", secret=True, kind="password"),
        FieldSpec("root_path", required=False, default="/Omni"),
    ]

    def fetch_token(self):
        resp = self.call("POST", "https://api.dropboxapi.com/oauth2/token", "sign-in",
                         data={"grant_type": "refresh_token", "refresh_token": self.secret("refresh_token")},
                         auth=(self.opt("app_key"), self.secret("app_secret")))
        body = resp.json()
        return body["access_token"], body.get("expires_in", 14400)

    @staticmethod
    def _arg(payload: dict) -> str:
        # The header must be ASCII: json.dumps escapes non-ASCII characters by default.
        return json.dumps(payload)

    def save(self, key, data, size, mime_type):
        path = f"{self.opt('root_path', '/Omni').rstrip('/')}/{key}"
        resp = self.call("POST", f"{CONTENT}/files/upload", "upload", data=data.read(), headers={
            **self.auth(), "Content-Type": "application/octet-stream",
            "Dropbox-API-Arg": self._arg({"path": path, "mode": "add", "autorename": False, "mute": True})})
        return resp.json()["id"]          # "id:…": stable even if the file is moved

    def open(self, ref):
        return self.stream("POST", f"{CONTENT}/files/download", "download",
                           headers={**self.auth(), "Dropbox-API-Arg": self._arg({"path": ref})})

    def delete(self, ref):
        # Dropbox answers 409 for business errors; an already deleted file is not an error here.
        resp = self.call("POST", f"{API}/files/delete_v2", "delete", ok=(409,), headers=self.auth(),
                         json={"path": ref})
        if resp.status_code == 409 and "not_found" not in resp.text:
            raise StorageError(f"{self.label}: delete failed (HTTP 409) — {self._reason(resp)}")
