"""Google Drive (Google Workspace), through the Drive API v3 with a service account.

A service account has no storage quota of its own: create a **shared drive**, add the service
account as a member (Content manager), and give the id of a folder of that shared drive.
"""
from __future__ import annotations

import json
from typing import ClassVar
from urllib.parse import quote

from google.auth.transport.requests import Request
from google.oauth2 import service_account

from modules.archives.storage import FieldSpec, StorageError
from modules.archives.storage_http import HttpProvider

API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
SCOPES = ["https://www.googleapis.com/auth/drive"]


class GoogleDriveProvider(HttpProvider):
    name = "gdrive"
    label = "Google Drive (shared drive)"
    fields: ClassVar[list[FieldSpec]] = [
        FieldSpec("service_account_json", secret=True, kind="textarea"),
        FieldSpec("folder_id"),
    ]

    def _info(self) -> dict:
        try:
            return json.loads(self.secret("service_account_json"))
        except ValueError as e:
            raise StorageError(f"{self.label}: the service account key is not valid JSON.") from e

    def account_key(self) -> str:
        return str(self._info().get("client_email", ""))

    def fetch_token(self):
        try:
            creds = service_account.Credentials.from_service_account_info(self._info(), scopes=SCOPES)
            creds.refresh(Request())
        except Exception as e:  # noqa: BLE001 — google-auth raises several types
            raise StorageError(f"{self.label}: sign-in failed — {type(e).__name__}.") from e
        return creds.token, 3000

    def save(self, key, data, size, mime_type):
        meta = {"name": key.replace("/", "__"), "parents": [self.opt("folder_id")],
                "appProperties": {"omni_key": key[:120]}}
        # Resumable upload: one session, one PUT (files are at most a few tens of MB).
        init = self.call("POST", f"{UPLOAD}?uploadType=resumable&supportsAllDrives=true", "upload", json=meta,
                         headers={**self.auth(), "X-Upload-Content-Type": mime_type,
                                  "X-Upload-Content-Length": str(size)})
        location = init.headers.get("Location")
        if not location:
            raise StorageError(f"{self.label}: upload failed — no upload session returned.")
        resp = self.call("PUT", location, "upload", data=data.read(), headers={"Content-Type": mime_type})
        return resp.json()["id"]

    def open(self, ref):
        return self.stream("GET", f"{API}/files/{quote(ref)}?alt=media&supportsAllDrives=true", "download",
                           headers=self.auth())

    def delete(self, ref):
        self.call("DELETE", f"{API}/files/{quote(ref)}?supportsAllDrives=true", "delete", ok=(404,),
                  headers=self.auth())
