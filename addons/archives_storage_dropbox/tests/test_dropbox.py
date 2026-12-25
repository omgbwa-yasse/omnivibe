"""Dropbox provider against a simulated Dropbox API v2 (responses)."""
from __future__ import annotations

import io
import json

import pytest
import responses

from addons.archives_storage_dropbox.provider import API, CONTENT, DropboxProvider
from modules.archives.storage_http import clear_token_cache

OPTIONS = {"app_key": "key", "root_path": "/Omni"}
SECRETS = {"app_secret": "dbx-secret", "refresh_token": "refresh"}


@pytest.fixture
def dropbox():
    clear_token_cache()
    files: dict[str, bytes] = {}
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        def token(request):
            assert "grant_type=refresh_token" in request.body and request.headers["Authorization"].startswith("Basic ")
            return 200, {}, json.dumps({"access_token": "sl.tok", "expires_in": 14400})
        rsps.add_callback(responses.POST, "https://api.dropboxapi.com/oauth2/token", token)

        def upload(request):
            arg = json.loads(request.headers["Dropbox-API-Arg"])
            assert arg["path"].startswith("/Omni/") and arg["mode"] == "add"
            fid = f"id:{len(files) + 1}"
            files[fid] = request.body
            return 200, {}, json.dumps({"id": fid})
        rsps.add_callback(responses.POST, f"{CONTENT}/files/upload", upload)

        def download(request):
            fid = json.loads(request.headers["Dropbox-API-Arg"])["path"]
            return (200, {}, files[fid]) if fid in files else (409, {}, json.dumps({"error_summary": "path/not_found"}))
        rsps.add_callback(responses.POST, f"{CONTENT}/files/download", download)

        def delete(request):
            fid = json.loads(request.body)["path"]
            if fid not in files:
                return 409, {}, json.dumps({"error_summary": "path_lookup/not_found/"})
            del files[fid]
            return 200, {}, "{}"
        rsps.add_callback(responses.POST, f"{API}/files/delete_v2", delete)
        yield files


def test_round_trip_and_idempotent_delete(dropbox):
    p = DropboxProvider(options=OPTIONS, secrets=SECRETS)
    ref = p.save("archives/1/doc/v1", io.BytesIO(b"%PDF dbx"), 8, "application/pdf")
    assert ref.startswith("id:") and b"".join(p.open(ref)) == b"%PDF dbx"
    p.delete(ref)
    p.delete(ref)               # already gone: not an error
    p.check()
    assert dropbox == {}
