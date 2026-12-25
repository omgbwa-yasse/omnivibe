"""Timestamp of the proof (RFC 3161), real authority over HTTP (mocked), qualified circuit, connectors screen."""
from __future__ import annotations

import io
import json
import zipfile
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from addons.connectors.models import ConnectorCall
from addons.connectors.services import ProviderError
from addons.documents_sign.tests.test_documents_sign import new, sign_as
from addons.documents_sign_qualified import services as q
from addons.documents_sign_qualified import tsp
from addons.documents_sign_qualified.models import QualifiedEnvelope, Timestamp
from omni.core.settings import set_setting
from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def ctx(db):
    return type("Ctx", (), {"entity": EntityFactory(), "boss": UserFactory(is_superuser=True, email="dg@example.org")})


def test_tsp_request_and_answer_round_trip():
    d, n = tsp.sha256(b"abc"), 12345
    info = tsp.read(tsp.demo_response(tsp.request(d, n), 9), d, n)
    assert info["serial"] == "9" and info["demo"]
    with pytest.raises(tsp.TspError):
        tsp.read(tsp.demo_response(tsp.request(d, n), 9), d, 999)          # someone else's nonce
    refused = tsp.seq(tsp.seq(tsp.integer(2), tsp.seq(tsp.tlv(0x0C, b"bad policy"))))
    with pytest.raises(tsp.TspError, match="bad policy"):
        tsp.read(refused, d, n)


def test_signed_request_gets_a_timestamp_in_its_proof(ctx):
    req = new(ctx, n=1)
    sign_as(req.signers.first())
    req.refresh_from_db()
    assert req.status == "signed"
    with req.proof.open("rb") as f:
        z = zipfile.ZipFile(io.BytesIO(f.read()))
    names = z.namelist()
    assert "horodatage.tsr" in names and "horodatage.json" in names
    summary = json.loads(z.read("horodatage.json"))
    journal = z.read("journal.json")
    assert summary["sha256"] == tsp.sha256(journal).hex() and summary["demo"] is True
    info = tsp.read(z.read("horodatage.tsr"), tsp.sha256(journal), None)
    assert info["serial"] == Timestamp.objects.get(request_id=req.pk).serial
    assert ConnectorCall.objects.filter(connector="timestamp", status="ok").count() == 1


def test_real_authority_over_http(ctx, monkeypatch):
    monkeypatch.setenv("OMNI_TSA_URL", "https://tsa.example.org/tsr")
    set_setting("documents_sign_qualified", "tsa_provider", "rfc3161", actor=ctx.boss, target_id=ctx.entity.pk)
    sent = {}

    def post(url, data, **kw):
        sent["url"], sent["ct"] = url, kw["headers"]["Content-Type"]
        return mock.Mock(status_code=200, headers={"Content-Type": "application/timestamp-reply"},
                         content=tsp.demo_response(data, 1))
    with mock.patch("addons.documents_sign_qualified.providers.requests.post", post):
        t = q.timestamp(b"document", entity_id=ctx.entity.pk)
    assert sent == {"url": "https://tsa.example.org/tsr", "ct": "application/timestamp-query"}
    assert t.provider == "rfc3161" and t.sha256 == tsp.sha256(b"document").hex()

    def down(url, data, **kw):
        return mock.Mock(status_code=503, headers={}, content=b"")
    with mock.patch("addons.documents_sign_qualified.providers.requests.post", down), pytest.raises((ValidationError, ProviderError)):  # noqa: E501
        q.timestamp(b"document", entity_id=ctx.entity.pk)
    assert ConnectorCall.objects.filter(connector="timestamp", status="error").exists()


def test_timestamp_down_does_not_block_the_signature(ctx, monkeypatch):
    monkeypatch.delenv("OMNI_TSA_URL", raising=False)
    set_setting("documents_sign_qualified", "tsa_provider", "rfc3161", actor=ctx.boss, target_id=ctx.entity.pk)
    req = new(ctx, n=1)
    sign_as(req.signers.first())
    req.refresh_from_db()
    assert req.status == "signed" and not Timestamp.objects.exists()


def test_qualified_circuit_with_demo_provider(ctx):
    req = new(ctx, n=2)
    e = q.send_qualified(ctx.boss, req)
    req.refresh_from_db()
    assert e.status == "sent" and e.ref.startswith("DEMO-") and req.status == "cancelled"
    with pytest.raises(ValidationError):
        q.send_qualified(ctx.boss, req)
    q.refresh(e)
    assert e.status == "sent"
    q.demo_answer(ctx.boss, e, True)
    e.refresh_from_db()
    assert e.status == "signed" and e.signed_pdf
    http = APIClient()
    http.force_authenticate(ctx.boss)
    r = http.get(f"/api/v1/documents_sign_qualified/requests/{req.pk}/signed.pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_qualified_needs_emails_and_rights(ctx):
    req = new(ctx, n=1)
    req.signers.update(email="")
    with pytest.raises(ValidationError, match="e-mail"):
        q.send_qualified(ctx.boss, req)
    stranger = UserFactory()
    http = APIClient()
    http.force_authenticate(stranger)
    assert http.post(f"/api/v1/documents_sign_qualified/requests/{req.pk}/send").status_code in (400, 403)
    assert not QualifiedEnvelope.objects.exists()


def test_connectors_overview_and_test_button(ctx, monkeypatch):
    http = APIClient()
    http.force_authenticate(ctx.boss)
    items = http.get(f"/api/v1/connectors?entity={ctx.entity.pk}").json()["items"]
    names = {i["name"]: i for i in items}
    assert names["timestamp"]["provider"] == "demo" and names["timestamp"]["missing"] == []
    r = http.post("/api/v1/connectors/timestamp/test", {"entity": ctx.entity.pk}, format="json")
    assert r.status_code == 200
    set_setting("documents_sign_qualified", "qualified_provider", "yousign", actor=ctx.boss, target_id=ctx.entity.pk)
    monkeypatch.delenv("OMNI_YOUSIGN_API_KEY", raising=False)
    r = http.post("/api/v1/connectors/qualified_signature/test", {"entity": ctx.entity.pk}, format="json")
    assert r.status_code == 400 and "OMNI_YOUSIGN_API_KEY" in r.json()["message"]
    monkeypatch.setenv("OMNI_YOUSIGN_API_KEY", "sk-secret-value")
    with mock.patch("addons.documents_sign_qualified.providers.requests.get",
                    side_effect=RuntimeError("token=sk-secret-value refused")):
        r = http.post("/api/v1/connectors/qualified_signature/test", {"entity": ctx.entity.pk}, format="json")
    assert r.status_code == 400
    call = ConnectorCall.objects.filter(connector="qualified_signature", status="error").get()
    assert "sk-secret-value" not in call.error and "sk-secret-value" not in r.json()["message"]
