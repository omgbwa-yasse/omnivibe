"""Google Drive provider against a simulated Drive API v3 (responses); sign-in is stubbed."""
from __future__ import annotations

import io
import json
import re

import pytest
import responses

from addons.archives_storage_gdrive.provider import API, UPLOAD, GoogleDriveProvider
from modules.archives.storage import StorageError
from modules.archives.storage_http import clear_token_cache

KEY = json.dumps({"type": "service_account", "client_email": "omni@project.iam.gserviceaccount.com"})


@pytest.fixture
def drive(monkeypatch):
    clear_token_cache()
    monkeypatch.setattr(GoogleDriveProvider, "fetch_token", lambda self: ("ya29.tok", 3000))
    files: dict[str, bytes] = {}
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        def init(request):
            meta = json.loads(request.body)
            assert meta["parents"] == ["FOLDER"] and "supportsAllDrives=true" in request.url
            return 200, {"Location": "https://upload.example/resumable/1"}, ""
        rsps.add_callback(responses.POST, re.compile(re.escape(UPLOAD) + r"\?uploadType=resumable"), init)

        def put(request):
            fid = f"f{len(files) + 1}"
            files[fid] = request.body
            return 200, {}, json.dumps({"id": fid})
        rsps.add_callback(responses.PUT, "https://upload.example/resumable/1", put)

        def get(request):
            fid = request.url.split("/files/")[1].split("?")[0]
            assert "alt=media" in request.url
            return (200, {}, files[fid]) if fid in files else (404, {}, "{}")
        rsps.add_callback(responses.GET, re.compile(re.escape(API) + r"/files/.+"), get)

        def delete(request):
            files.pop(request.url.split("/files/")[1].split("?")[0], None)
            return 204, {}, ""
        rsps.add_callback(responses.DELETE, re.compile(re.escape(API) + r"/files/.+"), delete)
        yield files


def test_round_trip(drive):
    p = GoogleDriveProvider(options={"folder_id": "FOLDER"}, secrets={"service_account_json": KEY})
    ref = p.save("archives/1/doc/v1", io.BytesIO(b"%PDF drive"), 10, "application/pdf")
    assert b"".join(p.open(ref)) == b"%PDF drive"
    p.delete(ref)
    p.check()
    assert drive == {}


def test_invalid_key_json():
    clear_token_cache()
    with pytest.raises(StorageError) as e:
        GoogleDriveProvider(options={"folder_id": "F"}, secrets={"service_account_json": "{not json"}).check()
    assert "not valid JSON" in str(e.value)
