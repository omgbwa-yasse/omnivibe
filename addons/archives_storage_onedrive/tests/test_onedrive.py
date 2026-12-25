"""OneDrive / SharePoint provider against a simulated Microsoft Graph (responses)."""
from __future__ import annotations

import io
import json
import re

import pytest
import responses

from addons.archives_storage_onedrive.provider import SIMPLE_LIMIT, OneDriveProvider
from modules.archives.storage import StorageError
from modules.archives.storage_http import clear_token_cache

OPTIONS = {"tenant_id": "contoso", "client_id": "app-1", "drive_id": "b!drive", "folder": "Omni"}
SECRETS = {"client_secret": "graph-secret"}
GRAPH = "https://graph.microsoft.com/v1.0/drives/b%21drive"


@pytest.fixture
def graph():
    clear_token_cache()
    files: dict[str, bytes] = {}
    calls = {"token": 0}
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        def token(request):
            calls["token"] += 1
            assert "client_secret=graph-secret" in request.body
            return 200, {}, json.dumps({"access_token": "tok", "expires_in": 3600})
        rsps.add_callback(responses.POST, "https://login.microsoftonline.com/contoso/oauth2/v2.0/token", token)

        def put(request):
            assert request.headers["Authorization"] == "Bearer tok"
            item = f"item{len(files) + 1}"
            files[item] = request.body
            return 201, {}, json.dumps({"id": item})
        rsps.add_callback(responses.PUT, re.compile(re.escape(GRAPH) + r"/root:/Omni/.+:/content"), put)

        session: dict = {}

        def create_session(request):
            session["data"] = b""
            return 200, {}, json.dumps({"uploadUrl": "https://upload.example/session1"})
        rsps.add_callback(responses.POST, re.compile(re.escape(GRAPH) + r"/root:/Omni/.+:/createUploadSession"),
                          create_session)

        def chunk(request):
            assert "Authorization" not in request.headers  # pre-authenticated URL
            match = re.match(r"bytes (\d+)-(\d+)/(\d+)", request.headers["Content-Range"])
            start, end, total = map(int, match.groups())
            session["data"] += request.body
            if end + 1 < total:
                return 202, {}, json.dumps({"nextExpectedRanges": [f"{end + 1}-"]})
            files["big"] = session["data"]
            return 201, {}, json.dumps({"id": "big"})
        rsps.add_callback(responses.PUT, "https://upload.example/session1", chunk)

        def get(request):
            item = request.url.split("/items/")[1].split("/")[0]
            return (200, {}, files[item]) if item in files else (404, {}, json.dumps({"error": {"message": "x"}}))
        rsps.add_callback(responses.GET, re.compile(re.escape(GRAPH) + r"/items/[^/]+/content"), get)

        def delete(request):
            files.pop(request.url.rsplit("/", 1)[1], None)
            return 204, {}, ""
        rsps.add_callback(responses.DELETE, re.compile(re.escape(GRAPH) + r"/items/[^/]+$"), delete)
        yield files, calls


def test_round_trip_and_token_cache(graph):
    files, calls = graph
    p = OneDriveProvider(options=OPTIONS, secrets=SECRETS)
    ref = p.save("archives/1/doc/v1", io.BytesIO(b"%PDF small"), 10, "application/pdf")
    assert b"".join(p.open(ref)) == b"%PDF small"
    p.delete(ref)
    p.check()
    assert files == {} and calls["token"] == 1          # one sign-in for all calls


def test_large_file_uses_upload_session(graph):
    files, _ = graph
    data = b"x" * (SIMPLE_LIMIT + 100_000)
    ref = OneDriveProvider(options=OPTIONS, secrets=SECRETS).save("archives/1/big/v1", io.BytesIO(data),
                                                                  len(data), "application/pdf")
    assert ref == "big" and files["big"] == data


def test_bad_secret_message_without_secret():
    clear_token_cache()
    with responses.RequestsMock() as rsps:
        rsps.add(responses.POST, "https://login.microsoftonline.com/contoso/oauth2/v2.0/token", status=401,
                 json={"error": "invalid_client", "error_description": "AADSTS7000215: Invalid client secret."})
        with pytest.raises(StorageError) as e:
            OneDriveProvider(options=OPTIONS, secrets=SECRETS).check()
    assert "HTTP 401" in str(e.value) and "Invalid client secret" in str(e.value)
    assert "graph-secret" not in str(e.value)
