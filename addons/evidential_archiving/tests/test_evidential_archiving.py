from unittest import mock

import pytest

from addons.evidential_archiving import services as s
from addons.evidential_archiving.models import Check, Seal
from modules.archives.services import archive as svc
from modules.archives.tests.conftest import pdf, records  # noqa: F401

pytestmark = pytest.mark.django_db


def _on(records):  # noqa: F811
    records.hall.enabled_modules = list(records.hall.enabled_modules or []) + ["archives", "evidential_archiving"]
    records.hall.save()


def test_versions_sealed_in_a_chain(records, django_capture_on_commit_callbacks):  # noqa: F811
    _on(records)
    with django_capture_on_commit_callbacks(execute=True):
        d = records.file()
        svc.add_version(document=d, actor=records.agent, upload=pdf("v2.pdf", b"%PDF-1.4\n%v2\n%%EOF\n"))
        records.file("Deuxième")
    seals = list(Seal.objects.filter(entity=records.hall).order_by("sequence"))
    assert [x.sequence for x in seals] == [1, 2, 3]
    assert seals[1].previous_hash == seals[0].chain_hash and seals[0].previous_hash == "0" * 64
    check = s.verify(records.hall.pk)
    assert check.ok and check.checked == 3
    assert s.attestation(d).startswith(b"%PDF")


def test_tampering_detected(records, django_capture_on_commit_callbacks):  # noqa: F811
    _on(records)
    with django_capture_on_commit_callbacks(execute=True):
        records.file()
        records.file("B")
    Seal.objects.filter(sequence=1, entity=records.hall).update(content_sha256="f" * 64)
    with mock.patch.object(s, "_reread", return_value="0" * 64):
        check = s.verify(records.hall.pk)
    assert not check.ok and 1 in check.broken_chain and check.altered_files == [1, 2]
    assert Check.objects.count() == 1


def test_backlog_sealed_when_added_later(records):  # noqa: F811
    records.file()
    assert not Seal.objects.exists()
    _on(records)
    assert s.seal_backlog(records.hall.pk) == 1 and s.seal_backlog(records.hall.pk) == 0
