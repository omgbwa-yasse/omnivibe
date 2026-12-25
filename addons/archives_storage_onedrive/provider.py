"""Microsoft OneDrive for Business / SharePoint document library, through Microsoft Graph.

App-only access (client credentials): register an application in Microsoft Entra ID with the
`Files.ReadWrite.All` (or `Sites.Selected`) application permission, admin consent, and give
the drive id of the target OneDrive or SharePoint library.
"""
from __future__ import annotations

from typing import ClassVar
from urllib.parse import quote

from modules.archives.storage import FieldSpec
from modules.archives.storage_http import HttpProvider

GRAPH = "https://graph.microsoft.com/v1.0"
SIMPLE_LIMIT = 4 * 1024 * 1024          # Graph: simple PUT up to 4 MB, upload session above
SESSION_CHUNK = 10 * 320 * 1024          # chunks must be multiples of 320 KiB


class OneDriveProvider(HttpProvider):
    name = "onedrive"
    label = "Microsoft OneDrive / SharePoint"
    fields: ClassVar[list[FieldSpec]] = [
        FieldSpec("tenant_id"),
        FieldSpec("client_id"),
        FieldSpec("client_secret", secret=True, kind="password"),
        FieldSpec("drive_id"),
        FieldSpec("folder", required=False, default="Omni"),
    ]

    def account_key(self) -> str:
        return f"{self.opt('tenant_id')}:{self.opt('client_id')}"

    def fetch_token(self):
        resp = self.call("POST", f"https://login.microsoftonline.com/{quote(self.opt('tenant_id'))}/oauth2/v2.0/token",
                         "sign-in", data={"grant_type": "client_credentials", "client_id": self.opt("client_id"),
                                          "client_secret": self.secret("client_secret"),
                                          "scope": "https://graph.microsoft.com/.default"})
        body = resp.json()
        return body["access_token"], body.get("expires_in", 3600)

    def _drive(self) -> str:
        return f"{GRAPH}/drives/{quote(self.opt('drive_id'))}"

    def save(self, key, data, size, mime_type):
        path = quote(f"{self.opt('folder', 'Omni').strip('/')}/{key}")
        if size <= SIMPLE_LIMIT:
            resp = self.call("PUT", f"{self._drive()}/root:/{path}:/content", "upload", data=data.read(),
                             headers={**self.auth(), "Content-Type": mime_type})
            return resp.json()["id"]
        session = self.call("POST", f"{self._drive()}/root:/{path}:/createUploadSession", "upload",
                            json={"item": {"@microsoft.graph.conflictBehavior": "replace"}}, headers=self.auth())
        upload_url = session.json()["uploadUrl"]   # pre-authenticated: no bearer token on chunk requests
        start, result = 0, None
        while start < size:
            chunk = data.read(SESSION_CHUNK)
            end = start + len(chunk) - 1
            result = self.call("PUT", upload_url, "upload", data=chunk,
                               headers={"Content-Range": f"bytes {start}-{end}/{size}"})
            start = end + 1
        return result.json()["id"] if result is not None else ""

    def open(self, ref):
        # Graph answers 302 to a pre-authenticated download URL; requests follows it.
        return self.stream("GET", f"{self._drive()}/items/{quote(ref)}/content", "download", headers=self.auth())

    def delete(self, ref):
        self.call("DELETE", f"{self._drive()}/items/{quote(ref)}", "delete", ok=(404,), headers=self.auth())
