"""Module 141 — per-app backups: round trip, copy to another entity, file parts, versions, integrity, rights."""
import datetime as dt
import json
import zipfile

import pytest
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile

import omni.urls  # noqa: F401 — fills the registries
from modules.backups import services as s
from modules.backups.models import BackupJob
from modules.garage.models import Vehicle
from omni import backup as engine
from omni.core.permissions import PermissionDenied
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def storage(settings, tmp_path):
    settings.OMNI_BACKUP_ROOT = tmp_path / "backups"
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def w():
    w = world("garage", extra=("garage.backup", "garage.restore", "ohs.backup", "ohs.restore"))
    w.owner = contact(w.a, "Jean Mbarga")
    w.car = Vehicle.objects.create(entity=w.a, customer=w.owner, plate="LT-1", make="Toyota")
    Vehicle.objects.create(entity=w.a, customer=w.owner, plate="LT-2", make="Renault")
    return w


def _backup(w, module="garage"):
    job = s.create_backup(actor=w.manager, entity=w.a, module=module)
    job.refresh_from_db()
    assert job.status == "ready", job.error
    return job


def _upload(job, *, names=None):
    folder = s.folder(job)
    names = names or [d["name"] for d in s.downloads(job)]
    files = [SimpleUploadedFile(n, (folder / n).read_bytes()) for n in names]
    return files[0], files[1:]


def _import(w, job, entity, actor=None):
    main, parts = _upload(job)
    imp = s.start_import(actor=actor or w.manager, entity=entity, module=job.module, main=main, parts=parts)
    imp.refresh_from_db()
    assert imp.status == "ready", imp.error
    return imp


def test_archive_holds_sql_jsonl_and_manifest(w):
    job = _backup(w)
    with zipfile.ZipFile(s.folder(job) / job.manifest["main"]["name"]) as z:
        names = set(z.namelist())
        sql = z.read("data.sql").decode()
        schema = z.read("schema.sql").decode()
    assert {"manifest.json", "schema.sql", "data.sql", "data.jsonl"} <= names
    assert "INSERT INTO" in sql and "LT-1" in sql and "CREATE TABLE" in schema
    assert job.manifest["counts"]["omni_garage.vehicle"] == 2
    assert job.manifest["version"] == engine.version_of("garage")


def test_only_the_entity_records(w):
    Vehicle.objects.create(entity=w.b, customer=contact(w.b, "Autre"), plate="ZZ-9", make="Kia")
    job = _backup(w)
    with zipfile.ZipFile(s.folder(job) / job.manifest["main"]["name"]) as z:
        assert "ZZ-9" not in z.read("data.jsonl").decode()


def test_restore_round_trip(w):
    job = _backup(w)
    Vehicle.objects.filter(plate="LT-2").delete()
    Vehicle.objects.filter(pk=w.car.pk).update(make="Changée")
    Vehicle.objects.create(entity=w.a, customer=w.owner, plate="NEW-3", make="Kia")
    imp = _import(w, job, w.a)
    assert imp.report["mode"] == "restore"
    assert sorted(Vehicle.objects.filter(entity=w.a).values_list("plate", flat=True)) == ["LT-1", "NEW-3"]
    s.confirm_import(actor=w.manager, job=imp)
    imp.refresh_from_db()
    assert imp.status == "done", imp.error
    assert sorted(Vehicle.objects.filter(entity=w.a).values_list("plate", flat=True)) == ["LT-1", "LT-2"]
    assert Vehicle.objects.get(pk=w.car.pk).make == "Toyota"          # same id: links from other apps hold
    assert imp.report["safety_backup"] and BackupJob.objects.get(pk=imp.report["safety_backup"]).automatic


def test_copy_into_another_entity(w):
    job = _backup(w)
    contact(w.b, "Jean Mbarga")                                       # found again by name
    imp = _import(w, job, w.b, actor=w.outsider)                     # holds the rights in entity B
    s.confirm_import(actor=w.outsider, job=imp)
    imp.refresh_from_db()
    assert imp.report["mode"] == "copy" and imp.report["created"] >= 2
    copies = Vehicle.objects.filter(entity=w.b)
    assert sorted(copies.values_list("plate", flat=True)) == ["LT-1", "LT-2"]
    assert all(v.customer.entity_id == w.b.pk for v in copies)
    assert Vehicle.objects.filter(entity=w.a).count() == 2


def test_files_split_in_parts(w, settings):
    from modules.ohs.models import Attachment, Hazard, HazardCategory, Site
    site = Site.objects.create(entity=w.a, code="S1", name="Atelier")
    cat = HazardCategory.objects.create(entity=w.a, code="PHY", name="Physique")
    hazard = Hazard.objects.create(entity=w.a, site=site, category=cat, activity="Soudure", severity=2, probability=2,
                                   assessed_on=dt.date(2026, 12, 1), review_due=dt.date(2027, 12, 1))
    for i in range(3):
        Attachment.objects.create(entity=w.a, hazard=hazard, title=f"Scan {i}",
                                  file=ContentFile(b"x" * 700_000, name=f"s{i}.pdf"))
    job = BackupJob.objects.create(entity=w.a, module="ohs", kind="backup", created_by=w.manager)
    job.manifest = engine.export("ohs", w.a, s.folder(job), part_size=1_000_000, stamp="t")
    job.status = "ready"
    job.save()
    assert len(job.manifest["parts"]) == 3 and len(job.manifest["files"]) == 3
    Attachment.objects.all().delete()
    imp = _import(w, job, w.a)
    assert not imp.report["refused"], imp.report["refused"]
    s.confirm_import(actor=w.manager, job=imp)
    imp.refresh_from_db()
    assert imp.report["files"] == 3, imp.report
    assert Attachment.objects.filter(entity=w.a).count() == 3


def test_tampered_archive_is_refused(w, tmp_path):
    job = _backup(w)
    src = s.folder(job) / job.manifest["main"]["name"]
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(bad, "w") as zout:
        for item in zin.namelist():
            data = zin.read(item)
            zout.writestr(item, data.replace(b"LT-1", b"XX-1") if item == "data.jsonl" else data)
    with pytest.raises(engine.BackupError, match="modifiée"):
        engine.read(bad, [])


def test_older_backup_is_upgraded_newer_refused(w, tmp_path, monkeypatch):
    job = _backup(w)
    archive = engine.read(s.folder(job) / job.manifest["main"]["name"], [])
    archive.manifest["version"] = "0.0.1"
    archive.lines[0]["fields"]["gone_field"] = "x"
    report = {}
    engine.upgrade(archive, report)
    assert report["from_version"] == "0.0.1" and "gone_field" in sum(report["dropped_fields"].values(), [])
    archive.manifest["version"] = "99.0.0"
    with pytest.raises(engine.BackupError, match="plus récente"):
        engine.upgrade(archive, {})


def test_rights(w):
    with pytest.raises(PermissionDenied):
        s.create_backup(actor=w.nobody, entity=w.a, module="garage")
    job = _backup(w)
    with pytest.raises(PermissionDenied):
        s.open_download(actor=w.nobody, job=job, name=job.manifest["main"]["name"])
    main, parts = _upload(job)
    with pytest.raises(PermissionDenied):
        s.start_import(actor=w.nobody, entity=w.a, module="garage", main=main, parts=parts)
    with pytest.raises(ValidationError):
        s.open_download(actor=w.manager, job=job, name="../../omni.sqlite3")


def test_wrong_app_refused(w):
    job = _backup(w)
    main, parts = _upload(job)
    imp = s.start_import(actor=w.manager, entity=w.a, module="ohs", main=main, parts=parts)
    imp.refresh_from_db()
    assert imp.status == "failed" and "garage" in imp.error


def test_api(w):
    from omni.vertical_testing import client
    c = client(w.manager)
    r = c.post("/api/v1/backups/garage", {"entity": w.a.pk}, format="json")
    assert r.status_code == 201, r.content
    data = c.get("/api/v1/backups/garage", {"entity": w.a.pk}).json()
    assert data["can"] == {"backup": True, "restore": True} and data["jobs"][0]["status"] == "ready"
    name = data["jobs"][0]["downloads"][0]["name"]
    resp = c.get(f"/api/v1/backups/jobs/{data['jobs'][0]['id']}/files/{name}")
    assert resp.status_code == 200 and json.loads(zipfile.ZipFile(
        __import__("io").BytesIO(b"".join(resp.streaming_content))).read("manifest.json"))["module"] == "garage"
    assert client(w.nobody).post("/api/v1/backups/garage", {"entity": w.a.pk}, format="json").status_code == 403
