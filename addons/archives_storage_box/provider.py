"""Box, through the Box Platform API with Client Credentials Grant (server authentication).

Create a Box Platform app with "Server Authentication (Client Credentials Grant)", enable
"Write all files and folders", have it authorized by the Box admin, then collaborate the app's
service account on the target folder.
"""
from __future__ import annotations

import json
from typing import ClassVar
from urllib.parse import quote

from modules.archives.storage import FieldSpec, StorageError
from modules.archives.storage_http import HttpProvider

API = "https://api.box.com/2.0"
UPLOAD = "https://upload.box.com/api/2.0/files/content"


class BoxProvider(HttpProvider):
    name = "box"
    label = "Box"
    fields: ClassVar[list[FieldSpec]] = [
        FieldSpec("client_id"),
        FieldSpec("client_secret", secret=True, kind="password"),
        FieldSpec("enterprise_id"),
        FieldSpec("folder_id", required=False, default="0"),
    ]

    def fetch_token(self):
        resp = self.call("POST", "https://api.box.com/oauth2/token", "sign-in",
                         data={"grant_type": "client_credentials", "client_id": self.opt("client_id"),
                               "client_secret": self.secret("client_secret"), "box_subject_type": "enterprise",
                               "box_subject_id": self.opt("enterprise_id")})
        body = resp.json()
        return body["access_token"], body.get("expires_in", 3600)

    def save(self, key, data, size, mime_type):
        attributes = {"name": key.replace("/", "__"), "parent": {"id": self.opt("folder_id", "0")}}
        resp = self.call("POST", UPLOAD, "upload", headers=self.auth(),
                         data={"attributes": json.dumps(attributes)},
                         files={"file": (attributes["name"], data, mime_type)})
        entries = resp.json().get("entries") or []
        if not entries:
            raise StorageError(f"{self.label}: upload failed — empty answer.")
        return str(entries[0]["id"])

    def open(self, ref):
        # Box answers 302 to a download URL; requests follows it.
        return self.stream("GET", f"{API}/files/{quote(ref)}/content", "download", headers=self.auth())

    def delete(self, ref):
        self.call("DELETE", f"{API}/files/{quote(ref)}", "delete", ok=(404,), headers=self.auth())
