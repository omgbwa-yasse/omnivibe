"""WebDAV provider against a simulated WebDAV server (responses)."""
from __future__ import annotations

import io
import re

import pytest
import requests
import responses

from addons.archives_storage_webdav.provider import WebDavProvider
from modules.archives.storage import StorageError

BASE = "https://cloud.example.org/remote.php/dav/files/omni/Archives"
OPTIONS = {"base_url": BASE, "username": "omni"}
SECRETS = {"password": "app-password"}


@pytest.fixture
def dav():
    files: dict[str, bytes] = {}
    folders: set[str] = set()
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        def path(request):
            assert request.headers["Authorization"].startswith("Basic ")
            return request.url.removeprefix(BASE + "/")

        def mkcol(request):
            p = path(request)
            if p in folders:
                return 405, {}, ""
            folders.add(p)
            return 201, {}, ""

        def put(request):
            p = path(request)
            if p.rsplit("/", 1)[0] not in folders:
                return 409, {}, "parent missing"
            files[p] = request.body
            return 201, {}, ""

        def get(request):
            p = path(request)
            return (200, {}, files[p]) if p in files else (404, {}, "")

        def delete(request):
            files.pop(path(request), None)
            return 204, {}, ""
        url = re.compile(re.escape(BASE) + "/.+")
        rsps.add_callback("MKCOL", url, mkcol)
        rsps.add_callback(responses.PUT, url, put)
        rsps.add_callback(responses.GET, url, get)
        rsps.add_callback(responses.DELETE, url, delete)
        yield files, folders


def test_round_trip_creates_folders(dav):
    files, folders = dav
    p = WebDavProvider(options=OPTIONS, secrets=SECRETS)
    ref = p.save("archives/1/doc/v1", io.BytesIO(b"%PDF dav"), 8, "application/pdf")
    assert {"archives", "archives/1", "archives/1/doc"} <= folders
    assert b"".join(p.open(ref)) == b"%PDF dav"
    p.delete(ref)
    p.check()
    assert files == {}


def test_unreachable_server():
    with responses.RequestsMock() as rsps:
        rsps.add("MKCOL", re.compile(".*"), body=requests.exceptions.ConnectionError("refused"))
        with pytest.raises(StorageError) as e:
            WebDavProvider(options=OPTIONS, secrets=SECRETS).check()
    assert "unreachable" in str(e.value) and "app-password" not in str(e.value)
