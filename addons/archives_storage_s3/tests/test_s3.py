"""S3 provider against moto (in-memory S3), and the full archive cycle on S3."""
from __future__ import annotations
from modules.archives.testing import rule_for

import io

import boto3
import pytest
from moto import mock_aws

from addons.archives_storage_s3.provider import S3Provider
from modules.archives import permissions as P
from modules.archives.models import DocumentVersion, StorageConfig
from modules.archives.services import archive as svc
from modules.archives.storage import StorageError
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

PDF = b"%PDF-1.4\n%%EOF\n"
OPTIONS = {"bucket": "omni-archives", "region": "eu-west-3", "access_key_id": "AKIATEST", "prefix": "omni/"}
SECRETS = {"secret_access_key": "s3cr3t-value"}


@pytest.fixture
def s3():
    with mock_aws():
        boto3.client("s3", region_name="eu-west-3").create_bucket(
            Bucket="omni-archives", CreateBucketConfiguration={"LocationConstraint": "eu-west-3"})
        yield boto3.client("s3", region_name="eu-west-3")


def test_round_trip_and_check(s3):
    p = S3Provider(options=OPTIONS, secrets=SECRETS)
    ref = p.save("archives/1/abc/v1", io.BytesIO(PDF), len(PDF), "application/pdf")
    assert ref == "omni/archives/1/abc/v1"
    head = s3.head_object(Bucket="omni-archives", Key=ref)
    assert head["ContentType"] == "application/pdf" and head["ServerSideEncryption"] == "AES256"
    assert b"".join(p.open(ref)) == PDF
    p.delete(ref)
    p.check()


def test_missing_bucket_is_a_readable_error(s3):
    p = S3Provider(options={**OPTIONS, "bucket": "nope"}, secrets=SECRETS)
    with pytest.raises(StorageError) as e:
        p.check()
    assert "NoSuchBucket" in str(e.value) and "s3cr3t" not in str(e.value)


@pytest.fixture
def archivist(db):
    hall = EntityFactory()
    user = holder(PositionFactory(unit=UnitFactory(entity=hall)), *P.ALL)
    node = svc.save_node(actor=user, entity_id=hall.id, code="1", title="Courrier", retention_rule_id=rule_for(hall.id, 0, "destroy").id)
    return hall, user, node


def test_entity_on_s3_full_cycle(s3, archivist, django_capture_on_commit_callbacks):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.utils import timezone

    from modules.archives.models import Document
    hall, user, node = archivist
    config = svc.save_storage_config(actor=user, entity_id=hall.id, provider="s3", options=OPTIONS, secrets=SECRETS)
    assert config.is_active and config.last_check_ok
    assert "s3cr3t-value" not in config.secrets_encrypted          # encrypted at rest

    doc = svc.file_document(actor=user, entity_id=hall.id, node_id=node.id, title="Lettre",
                            upload=SimpleUploadedFile("lettre.pdf", PDF))
    version = doc.versions.get()
    assert version.provider == "s3"
    assert s3.get_object(Bucket="omni-archives", Key=version.storage_ref)["Body"].read() == PDF

    doc = svc.close_document(document=doc, actor=user)
    Document.objects.filter(pk=doc.pk).update(disposal_due_on=timezone.localdate())
    with django_capture_on_commit_callbacks(execute=True):
        svc.destroy_document(document=Document.objects.get(pk=doc.pk), actor=user, reason="BE-1")
    assert s3.list_objects_v2(Bucket="omni-archives").get("KeyCount", 0) == 0     # object erased


def test_switching_provider_keeps_old_files_readable(s3, archivist):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from modules.archives import storage
    hall, user, node = archivist
    svc.save_storage_config(actor=user, entity_id=hall.id, provider="s3", options=OPTIONS, secrets=SECRETS)
    on_s3 = svc.file_document(actor=user, entity_id=hall.id, node_id=node.id, title="A",
                              upload=SimpleUploadedFile("a.pdf", PDF)).versions.get()
    svc.use_local_storage(actor=user, entity_id=hall.id)
    local = svc.file_document(actor=user, entity_id=hall.id, node_id=node.id, title="B",
                              upload=SimpleUploadedFile("b.pdf", PDF)).versions.get()
    assert (on_s3.provider, local.provider) == ("s3", "local")
    v = DocumentVersion.objects.select_related("document").get(pk=on_s3.pk)
    assert b"".join(storage.for_version(v).open(v.storage_ref)) == PDF   # still readable from S3


def test_failed_test_does_not_activate(s3, archivist):
    hall, user, node = archivist
    with pytest.raises(Exception) as e:
        svc.save_storage_config(actor=user, entity_id=hall.id, provider="s3",
                                options={**OPTIONS, "bucket": "nope"}, secrets=SECRETS)
    assert "NoSuchBucket" in str(e.value)
    assert not StorageConfig.objects.filter(entity_id=hall.id, is_active=True).exists()


def test_blank_secret_keeps_stored_one(s3, archivist):
    hall, user, node = archivist
    svc.save_storage_config(actor=user, entity_id=hall.id, provider="s3", options=OPTIONS, secrets=SECRETS)
    config = svc.save_storage_config(actor=user, entity_id=hall.id, provider="s3",
                                     options={**OPTIONS, "prefix": "other/"}, secrets={"secret_access_key": ""})
    assert config.secrets == SECRETS and config.options["prefix"] == "other/"


def test_storage_api_never_returns_secrets(s3, archivist):
    from rest_framework.test import APIClient
    hall, user, node = archivist
    svc.save_storage_config(actor=user, entity_id=hall.id, provider="s3", options=OPTIONS, secrets=SECRETS)
    client = APIClient()
    client.force_authenticate(user)
    body = client.get(f"/api/v1/archives/storage?entity={hall.id}").json()
    assert body["active"] == "s3" and "s3cr3t-value" not in str(body)
    s3_config = next(c for c in body["configs"] if c["provider"] == "s3")
    assert s3_config["secrets_set"] == ["secret_access_key"]
    assert {p["name"] for p in body["providers"]} >= {"local", "s3", "onedrive", "gdrive", "box", "dropbox", "webdav"}
