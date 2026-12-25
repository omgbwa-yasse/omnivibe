"""Module 123 — read, map, simulate, import, per-line errors, rights, the three importers."""
from __future__ import annotations

import datetime as dt
import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook
from rest_framework.test import APIClient

from modules.archives import permissions as AP
from modules.archives.models import FilingNode
from modules.contacts import permissions as KP
from modules.contacts.models import Contact
from modules.data_import import services
from modules.data_import.models import ImportJob
from modules.data_import.parsing import read_table
from modules.tasks import permissions as TP
from modules.tasks.models import Task
from omni import imports
from omni.core.models import AuditLog
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

CONTACTS_CSV = (
    "Type;Nom;Prénom;Organisation;Courriel;Étiquettes\n"
    "Organisation;Préfecture du Wouri;;;prefecture@example.cm;État, Douala\n"
    "Personne;Mbia;Clarisse;Préfecture du Wouri;c.mbia@example.cm;\n"
    "Personne;;;;sans-nom@example.cm;\n"
    "Robot;R2;;;;\n"
    "Personne;Etoundi;Paul;Inconnue SA;;\n"
).encode("utf-8-sig")


def xlsx(rows: list[list]) -> bytes:
    wb = Workbook()
    for r in rows:
        wb.active.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture
def org(db):
    entity = EntityFactory()
    unit = UnitFactory(entity=entity)
    admin = holder(PositionFactory(unit=unit), KP.VIEW, KP.ADD, TP.VIEW, TP.ADD, AP.VIEW, AP.MANAGE_PLAN)
    reader = holder(PositionFactory(unit=unit), KP.VIEW)
    return type("Org", (), dict(entity=entity, admin=admin, reader=reader))


def analyse(org, code, name, raw, actor=None):
    return services.analyse(actor=actor or org.admin, entity_id=org.entity.pk, importer_code=code, file_name=name,
                            raw=raw)


def test_read_csv_semicolon_cp1252_and_xlsx():
    headers, rows = read_table("a.csv", "Nom;Ville\nÉcole;Douala\n\n".encode("cp1252"))
    assert headers == ["Nom", "Ville"] and rows == [["École", "Douala"]]
    headers, rows = read_table("b.csv", b"name,city\nA,B,extra\nC\n")
    assert rows == [["A", "B"], ["C", ""]]
    headers, rows = read_table("c.xlsx", xlsx([["Titre", "Échéance", "N"], ["T", dt.datetime(2026, 12, 15), 3.0]]))
    assert rows == [["T", "2026-12-15", "3"]]


@pytest.mark.parametrize("name,raw", [("a.pdf", b"%PDF"), ("a.csv", b"only header\n"), ("a.xlsx", b"not zip"),
                                      ("a.xlsx", b"PK broken"), ("a.csv", b"a\x00b\nc\n"),
                                      ("a.csv", b"x" * (5 * 1024 * 1024 + 1))])
def test_bad_files_are_refused(name, raw):
    with pytest.raises(ValidationError):
        read_table(name, raw)


def test_a02_mapping_ignores_case_accents_and_aliases(org):
    job = analyse(org, "contacts", "c.csv", CONTACTS_CSV)
    assert job.mapping == {"kind": 0, "name": 1, "first_name": 2, "company": 3, "email": 4, "tags": 5}
    assert job.total == 5 and job.status == "draft"


def test_a03_simulation_changes_nothing_and_reports_each_line(org):
    job = analyse(org, "contacts", "c.csv", CONTACTS_CSV)
    r = services.run(actor=org.admin, job=job, mapping=job.mapping, dry_run=True)
    assert (r["total"], r["created"], r["failed"]) == (5, 2, 3)
    assert [e["row"] for e in r["errors"]] == [4, 5, 6]
    assert any("Inconnue SA" in m for m in r["errors"][2]["messages"])
    assert Contact.objects.count() == 0
    job.refresh_from_db()
    assert job.status == "draft"


def test_a04_import_creates_valid_lines_and_links_people(org):
    job = analyse(org, "contacts", "c.csv", CONTACTS_CSV)
    r = services.run(actor=org.admin, job=job, mapping=job.mapping, dry_run=False)
    assert r["created"] == 2
    pref = Contact.objects.get(name="Préfecture du Wouri")
    assert pref.kind == "company" and pref.tags == ["Douala", "État"]
    assert Contact.objects.get(name="Clarisse Mbia").company_id == pref.pk
    job.refresh_from_db()
    assert job.status == "done" and job.rows == [] and job.failed == 3
    assert AuditLog.objects.filter(action="data_import.done", object_id=str(job.pk)).exists()
    with pytest.raises(ValidationError):                                   # once only
        services.run(actor=org.admin, job=job, mapping=job.mapping, dry_run=False)
    again = analyse(org, "contacts", "c.csv", CONTACTS_CSV)                 # duplicates refused line by line
    second = services.run(actor=org.admin, job=again, mapping=again.mapping, dry_run=False)
    assert second["created"] == 0 and "Préfecture du Wouri" in second["errors"][0]["messages"][0]


def test_rights_required_columns_and_owner(org):
    with pytest.raises(PermissionDenied):
        analyse(org, "contacts", "c.csv", CONTACTS_CSV, actor=org.reader)
    job = analyse(org, "contacts", "c.csv", CONTACTS_CSV)
    with pytest.raises(ValidationError, match="Nom|Name"):
        services.run(actor=org.admin, job=job, mapping={"kind": 0}, dry_run=True)
    with pytest.raises(PermissionDenied):
        services.run(actor=org.reader, job=job, mapping=job.mapping, dry_run=True)
    with pytest.raises(LookupError):
        analyse(org, "nope", "c.csv", CONTACTS_CSV)


def test_tasks_importer_from_excel(org):
    raw = xlsx([["Titre", "Priorité", "Échéance"], ["Budget 2027", "Haute", dt.datetime(2026, 12, 15)],
                ["Archives", "", "31/12/2026"], ["Mauvaise", "Énorme", ""], ["Date", "", "demain"]])
    job = analyse(org, "tasks", "t.xlsx", raw)
    r = services.run(actor=org.admin, job=job, mapping=job.mapping, dry_run=False)
    assert r["created"] == 2 and [e["row"] for e in r["errors"]] == [4, 5]
    budget = Task.objects.get(title="Budget 2027")
    assert budget.priority == "high" and budget.due_on == dt.date(2026, 12, 15)
    assert Task.objects.get(title="Archives").priority == "normal"


def test_filing_plan_importer_parents_first(org):
    raw = ("Code;Intitulé;Code parent;Durée;Sort final\n1;Administration;;10;Revoir\n1.2;Courrier;1;5;Détruire\n"
           "3.1;Orphelin;3;5;Détruire\n4;Sans durée;;x;Conserver\n").encode()
    job = analyse(org, "filing_plan", "p.csv", raw)
    assert job.mapping == {"code": 0, "title": 1, "parent_code": 2, "retention_years": 3, "final_action": 4}
    r = services.run(actor=org.admin, job=job, mapping=job.mapping, dry_run=False)
    assert r["created"] == 2 and [e["row"] for e in r["errors"]] == [4, 5]
    assert FilingNode.objects.get(code="1.2").parent.code == "1"


def test_every_importer_is_registered():
    assert {"contacts", "tasks", "filing_plan"} <= {i.code for i in imports.all_importers()}


def test_api_flow(org):
    c = APIClient()
    c.force_authenticate(org.admin)
    e = org.entity.pk
    assert {i["code"] for i in c.get(f"/api/v1/imports/importers?entity={e}").json()} >= {"contacts", "tasks"}
    r = c.post("/api/v1/imports/analyse", {"entity": e, "importer": "contacts",
                                           "file": SimpleUploadedFile("c.csv", CONTACTS_CSV)}, format="multipart")
    assert r.status_code == 201 and r.json()["headers"][1] == "Nom" and len(r.json()["preview"]) == 5
    job_id, mapping = r.json()["id"], r.json()["mapping"]
    d = c.get(f"/api/v1/imports/{job_id}").json()
    assert d["status"] == "draft" and any(f["name"] == "name" and f["required"] for f in d["fields"])
    sim = c.post(f"/api/v1/imports/{job_id}/run", {"mapping": mapping, "dry_run": True}, format="json").json()
    assert sim["created"] == 2 and sim["dry_run"] is True
    done = c.post(f"/api/v1/imports/{job_id}/run", {"mapping": mapping, "dry_run": False}, format="json")
    assert done.status_code == 200 and Contact.objects.count() == 2
    history = c.get(f"/api/v1/imports/jobs?entity={e}").json()
    assert history[0]["file_name"] == "c.csv" and history[0]["created"] == 2
    assert c.post("/api/v1/imports/analyse", {"entity": e, "importer": "zzz",
                                              "file": SimpleUploadedFile("c.csv", CONTACTS_CSV)},
                  format="multipart").status_code == 422
    assert c.post("/api/v1/imports/analyse", {"entity": e, "importer": "contacts"},
                  format="multipart").status_code == 422
    other = APIClient()
    other.force_authenticate(org.reader)
    assert other.get(f"/api/v1/imports/{job_id}").status_code == 404
    assert other.post(f"/api/v1/imports/{job_id}/run", {"mapping": mapping}, format="json").status_code == 404
    assert [i["code"] for i in other.get(f"/api/v1/imports/importers?entity={e}").json()] == []
    assert ImportJob.objects.count() == 1
