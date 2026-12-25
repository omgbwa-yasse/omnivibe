"""Rights, confidentiality, journaled downloads, isolation, API contract, N+1, migrations."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection

from modules.archives.selectors import visible_documents
from omni.core.audit import history

from .conftest import PDF, api_as, pdf


def test_isolation(records):
    records.file()
    assert visible_documents(records.outsider).count() == 0
    assert api_as(records.outsider).get(f"/api/v1/archives/plan?entity={records.hall.id}").json() == []


def test_confidential_title_and_file_hidden(records):
    doc = records.file(title="Dossier disciplinaire", confidential=True)
    reader = api_as(records.reader)
    data = reader.get(f"/api/v1/archives/documents/{doc.id}").json()
    assert data["masked"] and data["title"] != "Dossier disciplinaire" and data["versions"][0]["filename"] == ""
    assert "download" not in data["allowed_actions"]
    assert reader.get(f"/api/v1/archives/documents/{doc.id}/download").status_code == 403
    as_archivist = api_as(records.archivist).get(f"/api/v1/archives/documents/{doc.id}").json()
    assert as_archivist["title"] == "Dossier disciplinaire"


def test_download_is_journaled(records):
    doc = records.file()
    r = api_as(records.reader).get(f"/api/v1/archives/documents/{doc.id}/download")
    assert r.status_code == 200 and b"".join(r.streaming_content) == PDF
    assert r["Content-Disposition"].startswith("attachment") and r["X-Content-Type-Options"] == "nosniff"
    entry = history(doc).first()
    assert (entry.action, entry.actor, entry.data) == ("document.downloaded", records.reader, {"version": 1})


def test_api_file_multipart_and_errors(records):
    c = api_as(records.agent)
    r = c.post("/api/v1/archives/documents", {"entity_id": records.hall.id, "node_id": records.mail_node.id,
                                              "title": "Convocation", "file": pdf()}, format="multipart")
    assert r.status_code == 201, r.json()
    doc = r.json()
    assert doc["versions"][0]["sha256"]
    assert set(doc["allowed_actions"]) == {"download", "update", "add_version", "close"}
    bad = c.post("/api/v1/archives/documents", {"entity_id": records.hall.id, "node_id": records.mail_node.id,
                                                "title": "X", "file": SimpleUploadedFile("x.pdf", b"MZ exe")},
                 format="multipart")
    assert bad.status_code == 422 and "file" in bad.json()["errors"]
    v = c.post(f"/api/v1/archives/documents/{doc['id']}/versions", {"file": pdf("v2.pdf", PDF + b"%2")},
               format="multipart")
    assert v.status_code == 201 and len(v.json()["versions"]) == 2


def test_api_lifecycle_and_due_list(records):
    from django.utils import timezone

    from modules.archives.models import Document
    c, archivist = api_as(records.agent), api_as(records.archivist)
    doc = records.file()
    assert c.post(f"/api/v1/archives/documents/{doc.id}/close").json()["status"] == "closed"
    assert archivist.post(f"/api/v1/archives/documents/{doc.id}/destroy_files", {"reason": "x"},
                          format="json").status_code == 409  # not due yet
    Document.objects.filter(pk=doc.pk).update(disposal_due_on=timezone.localdate())
    due = archivist.get(f"/api/v1/archives/documents?entity={records.hall.id}&due=true").json()["data"]
    assert [d["id"] for d in due] == [str(doc.id)] and due[0]["allowed_actions"] == ["download", "destroy"]
    r = archivist.post(f"/api/v1/archives/documents/{doc.id}/destroy_files", {"reason": "Bordereau 1"}, format="json")
    assert r.json()["status"] == "destroyed" and r.json()["versions"][0]["available"] is False
    assert c.get(f"/api/v1/archives/documents/{doc.id}/download").status_code == 403


def test_api_disposal_list_pdf(records):
    """A08 — the signed disposal list is a PDF, reserved to those who may destroy."""
    from django.utils import timezone

    from modules.archives.models import Document

    doc = records.file(title="Facture ENEO")
    api_as(records.agent).post(f"/api/v1/archives/documents/{doc.id}/close")
    Document.objects.filter(pk=doc.pk).update(disposal_due_on=timezone.localdate())
    url = f"/api/v1/archives/documents/disposal-list?entity={records.hall.id}"
    r = api_as(records.archivist).get(url)
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    assert r.content.startswith(b"%PDF") and len(r.content) > 500
    assert b"Facture ENEO" in r.content and b"BE-" + str(records.hall.id).encode() in r.content
    assert r["Content-Disposition"].startswith("attachment")
    assert api_as(records.agent).get(url).status_code == 403
    assert api_as(records.outsider).get(url).status_code == 404


def test_api_storage_needs_right(records):
    """Storage settings are reserved to `archives.manage_storage`; other entities stay invisible."""
    url = f"/api/v1/archives/storage?entity={records.hall.id}"
    body = api_as(records.archivist).get(url).json()
    assert body["active"] == "local" and "local" in {p["name"] for p in body["providers"]}
    assert api_as(records.agent).get(url).status_code == 403
    assert api_as(records.outsider).get(url).status_code == 404
    assert api_as(records.archivist).get(
        f"/api/v1/archives/plan/permissions?entity={records.hall.id}"
    ).json()["manage_storage"] is True


def test_api_checklist_and_plan(records):
    c = api_as(records.archivist)
    assert c.get(f"/api/v1/archives/plan/checklist?entity={records.hall.id}").json()["complete"] is True
    r = c.post("/api/v1/archives/retention-rules",
               {"entity_id": records.hall.id, "code": "R10-MP", "title": "Marchés publics", "retention_years": 10,
                "final_action": "review", "legal_reference": "Décret n° 2018/366 portant Code des marchés publics"},
               format="json")
    assert r.status_code == 201 and r.json()["legal_reference"].startswith("Décret")
    rule_id = r.json()["id"]
    r = c.post("/api/v1/archives/plan", {"entity_id": records.hall.id, "code": "3", "title": "Marchés publics",
                                         "retention_rule_id": rule_id}, format="json")
    assert r.status_code == 201 and r.json()["rule"]["code"] == "R10-MP"
    r = c.post("/api/v1/archives/plan", {"entity_id": records.hall.id, "code": "3.1", "title": "Avis d'appel",
                                         "parent_id": r.json()["id"]}, format="json")
    assert r.json()["retention_rule_id"] is None and r.json()["inherited_rule"] is True
    assert r.json()["rule"]["code"] == "R10-MP"
    rules = c.get(f"/api/v1/archives/retention-rules?entity={records.hall.id}").json()
    assert next(x for x in rules if x["code"] == "R10-MP")["nodes_count"] == 1
    c.delete(f"/api/v1/archives/plan/{r.json()['id']}")
    codes = [n["code"] for n in c.get(f"/api/v1/archives/plan?entity={records.hall.id}").json()]
    assert codes == ["1", "1.2", "2", "3", "3.1"]
    assert api_as(records.agent).post("/api/v1/archives/plan", {"entity_id": records.hall.id, "code": "9",
                                                                "title": "x"}, format="json").status_code == 403


def test_api_search_and_no_delete(records):
    records.file(title="Convocation du conseil")
    records.file(title="Facture ENEO")
    c = api_as(records.reader)
    assert [d["title"] for d in c.get("/api/v1/archives/documents?q=eneo").json()["data"]] == ["Facture ENEO"]
    doc_id = c.get("/api/v1/archives/documents").json()["data"][0]["id"]
    assert c.delete(f"/api/v1/archives/documents/{doc_id}").status_code == 405


def test_api_list_query_count_is_constant(records):
    from django.test.utils import CaptureQueriesContext

    def count(n: int) -> int:
        for i in range(n):
            records.file(title=f"Doc {i}")
        with CaptureQueriesContext(connection) as ctx:
            api_as(records.archivist).get("/api/v1/archives/documents?limit=100").json()
        return len(ctx.captured_queries)

    assert count(3) == count(10)


@pytest.mark.django_db(transaction=True)
def test_migrations_are_reversible():
    call_command("migrate", "omni_archives", "zero", verbosity=0)
    assert "omni_archives_document" not in connection.introspection.table_names()
    call_command("migrate", verbosity=0)
    assert "omni_archives_document" in connection.introspection.table_names()
