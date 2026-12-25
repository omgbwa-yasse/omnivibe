"""Add-on documents_sign: request, code, signature, chained evidence, certificate, proof, refusals, safety."""

from __future__ import annotations

import base64
import io
import json
import re
import struct
import zipfile
import zlib

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import Client
from rest_framework.test import APIClient

from addons.documents_sign import services as ds
from addons.documents_sign.models import SignatureRequest
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"


def png() -> str:
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    w, h = 120, 40
    raw = b"".join(b"\x00" + bytes((x * 7 + y * 3) % 256 for x in range(w)) for y in range(h))
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 0))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(data).decode()


@pytest.fixture
def ctx(db):
    return type("Ctx", (), {"entity": EntityFactory(), "boss": UserFactory(is_superuser=True, email="dg@example.org")})


def new(ctx, n=2):
    people = [{"name": f"Signataire {i}", "email": f"s{i}@example.org"} for i in range(1, n + 1)]
    return ds.create(
        actor=ctx.boss,
        entity_id=ctx.entity.pk,
        title="Contrat de bail",
        pdf=PDF,
        filename="bail.pdf",
        signers=people,
        message="Merci de signer.",
    )


def code_of(email: str) -> str:
    return re.search(r"\b(\d{6})\b", [m for m in mail.outbox if m.to == [email]][-1].body).group(1)


def sign_as(signer, **kw):
    ds.send_code(signer)
    return ds.sign(
        signer,
        code=code_of(signer.email),
        typed_name=signer.name,
        signature=png(),
        consent=True,
        ip="10.0.0.1",
        user_agent="pytest",
        **kw,
    )


def test_everybody_signs_then_certificate_and_proof(ctx, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        req = new(ctx)
    assert len(mail.outbox) == 2 and "/signer/" in mail.outbox[0].body
    first, second = req.signers.all()
    sign_as(first)
    req.refresh_from_db()
    assert req.status == "pending" and not req.certificate
    with django_capture_on_commit_callbacks(execute=True):
        sign_as(second)
    req.refresh_from_db()
    first.refresh_from_db()
    second.refresh_from_db()
    assert req.status == "signed" and req.completed_at and req.certificate.read().startswith(b"%PDF-")
    assert first.evidence_sha256 != second.evidence_sha256 and len(second.evidence_sha256) == 64
    z = zipfile.ZipFile(io.BytesIO(req.proof.read()))
    assert {"bail.pdf", "certificat-de-signature.pdf", "journal.json", "signature-1.png"} <= set(z.namelist())
    log = json.loads(z.read("journal.json"))
    assert log["document_sha256"] == ds.sha(PDF) and [s["name"] for s in log["signers"]] == [
        "Signataire 1",
        "Signataire 2",
    ]
    assert z.read("bail.pdf") == PDF
    assert mail.outbox[-1].to == ["dg@example.org"]  # the sender is told


def test_wrong_code_no_consent_no_drawing(ctx):
    s = new(ctx, 1).signers.get()
    ds.send_code(s)
    with pytest.raises(ValidationError, match="Code"):
        ds.sign(s, code="000000", typed_name="X Y", signature=png(), consent=True, ip="", user_agent="")
    with pytest.raises(ValidationError, match="Cochez"):
        ds.sign(s, code=code_of(s.email), typed_name="X Y", signature=png(), consent=False, ip="", user_agent="")
    with pytest.raises(ValidationError, match="Tracez"):
        ds.sign(
            s,
            code=code_of(s.email),
            typed_name="X Y",
            signature="data:image/png;base64,AAAA",
            consent=True,
            ip="",
            user_agent="",
        )


def test_decline_stops_the_request(ctx):
    req = new(ctx)
    first, second = req.signers.all()
    ds.decline(first, reason="Le loyer est faux.", ip="1.2.3.4")
    req.refresh_from_db()
    assert req.status == "declined"
    with pytest.raises(ValidationError, match="plus à signer"):
        sign_as(second)


def test_only_pdf_and_rights(ctx):
    with pytest.raises(ValidationError, match="PDF"):
        ds.create(
            actor=ctx.boss,
            entity_id=ctx.entity.pk,
            title="x",
            pdf=b"hello",
            filename="a.txt",
            signers=[{"name": "A", "email": "a@example.org"}],
        )
    with pytest.raises(PermissionDenied):
        ds.create(
            actor=UserFactory(),
            entity_id=ctx.entity.pk,
            title="x",
            pdf=PDF,
            filename="a.pdf",
            signers=[{"name": "A", "email": "a@example.org"}],
        )


def test_public_page_shows_no_other_contact_details(ctx):
    req = new(ctx)
    s = req.signers.first()
    data = Client().get(f"/api/v1/sign/{s.token}").json()
    assert data["title"] == "Contrat de bail" and data["code_needed"] is True
    assert "s2@example.org" not in json.dumps(data) and "s1@example.org" not in json.dumps(data)
    assert Client().get(f"/api/v1/sign/{s.token}/file/original").getvalue() == PDF
    assert Client().get(f"/api/v1/sign/{s.token}/file/proof").status_code == 404


def test_staff_api_upload_and_list(ctx):
    c = APIClient()
    c.force_authenticate(ctx.boss)
    f = io.BytesIO(PDF)
    f.name = "devis.pdf"
    r = c.post(
        "/api/v1/documents_sign/requests",
        {
            "entity": ctx.entity.pk,
            "title": "Devis 12",
            "file": f,
            "signers": json.dumps([{"name": "Client", "email": "client@example.org"}]),
        },
        format="multipart",
    )
    assert r.status_code == 201, r.content
    rows = c.get(f"/api/v1/documents_sign/requests?entity={ctx.entity.pk}").json()
    assert rows[0]["title"] == "Devis 12" and rows[0]["signers"][0]["url"].count("/signer/") == 1
    pk = rows[0]["id"]
    assert c.post(f"/api/v1/documents_sign/requests/{pk}/cancel").json()["status"] == "cancelled"
    assert SignatureRequest.objects.get(pk=pk).status == "cancelled"
