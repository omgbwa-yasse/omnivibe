"""Box provider against a simulated Box API (responses)."""
from __future__ import annotations

import io
import json
import re

import pytest
import responses

from addons.archives_storage_box.provider import API, UPLOAD, BoxProvider
from modules.archives.storage import StorageError
from modules.archives.storage_http import clear_token_cache

OPTIONS = {"client_id": "box-app", "enterprise_id": "123", "folder_id": "42"}
SECRETS = {"client_secret": "box-secret"}


@pytest.fixture
def box():
    clear_token_cache()
    files: dict[str, bytes] = {}
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        def token(request):
            assert "box_subject_type=enterprise" in request.body and "box_subject_id=123" in request.body
            return 200, {}, json.dumps({"access_token": "box-tok", "expires_in": 3600})
        rsps.add_callback(responses.POST, "https://api.box.com/oauth2/token", token)

        def upload(request):
            body = request.body if isinstance(request.body, bytes) else request.body.encode()
            assert b'"parent": {"id": "42"}' in body
            fid = str(1000 + len(files))
            files[fid] = body.split(b"\r\n\r\n", 2)[-1].rsplit(b"\r\n--", 1)[0]
            return 201, {}, json.dumps({"entries": [{"id": fid}]})
        rsps.add_callback(responses.POST, UPLOAD, upload)

        def get(request):
            fid = request.url.split("/files/")[1].split("/")[0]
            return (200, {}, files[fid]) if fid in files else (404, {}, "{}")
        rsps.add_callback(responses.GET, re.compile(re.escape(API) + r"/files/\d+/content"), get)

        def delete(request):
            files.pop(request.url.rsplit("/", 1)[1], None)
            return 204, {}, ""
        rsps.add_callback(responses.DELETE, re.compile(re.escape(API) + r"/files/\d+$"), delete)
        yield files


def test_round_trip(box):
    p = BoxProvider(options=OPTIONS, secrets=SECRETS)
    ref = p.save("archives/1/doc/v1", io.BytesIO(b"%PDF box"), 8, "application/pdf")
    assert b"".join(p.open(ref)) == b"%PDF box"
    p.delete(ref)
    p.check()
    assert box == {}


def test_forbidden_folder():
    clear_token_cache()
    with responses.RequestsMock() as rsps:
        rsps.add(responses.POST, "https://api.box.com/oauth2/token", json={"access_token": "t", "expires_in": 3600})
        rsps.add(responses.POST, UPLOAD, status=403, json={"message": "Access denied - insufficient permission"})
        with pytest.raises(StorageError) as e:
            BoxProvider(options=OPTIONS, secrets=SECRETS).check()
    assert "HTTP 403" in str(e.value) and "insufficient permission" in str(e.value)
