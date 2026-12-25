"""WebDAV: Nextcloud, ownCloud, Seafile, SharePoint on-premises, any WebDAV server.

Base URL example (Nextcloud): https://cloud.example.org/remote.php/dav/files/omni/Archives
Use an application password rather than the account password.
"""
from __future__ import annotations

from typing import ClassVar
from urllib.parse import quote

from modules.archives.storage import FieldSpec
from modules.archives.storage_http import HttpProvider


class WebDavProvider(HttpProvider):
    name = "webdav"
    label = "WebDAV (Nextcloud, NAS Synology/QNAP…)"
    fields: ClassVar[list[FieldSpec]] = [
        FieldSpec("base_url"),
        FieldSpec("username"),
        FieldSpec("password", secret=True, kind="password"),
    ]

    def _url(self, path: str) -> str:
        return f"{self.opt('base_url').rstrip('/')}/{quote(path)}"

    def _auth(self) -> tuple[str, str]:
        return self.opt("username"), self.secret("password")

    def save(self, key, data, size, mime_type):
        parts = key.split("/")[:-1]
        for i in range(1, len(parts) + 1):  # create missing folders; 405 = already exists
            self.call("MKCOL", self._url("/".join(parts[:i])), "create folder", ok=(405,), auth=self._auth())
        self.call("PUT", self._url(key), "upload", data=data.read(), auth=self._auth(),
                  headers={"Content-Type": mime_type})
        return key

    def open(self, ref):
        return self.stream("GET", self._url(ref), "download", auth=self._auth())

    def delete(self, ref):
        self.call("DELETE", self._url(ref), "delete", ok=(404,), auth=self._auth())
