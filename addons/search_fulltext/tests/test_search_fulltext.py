import pytest
from django.core.files.base import ContentFile

from addons.search_fulltext import services as s
from addons.search_fulltext.models import AttachmentText
from omni.core.models import RecordAttachment
from omni.testing import PositionFactory, UnitFactory, UserFactory, contact, holder

pytestmark = pytest.mark.django_db


def _attach(obj, name, data, mime):
    att = RecordAttachment(entity_id=obj.entity_id, res_model=obj._meta.label_lower, res_id=str(obj.pk),
                           name=name, size=len(data), mime=mime)
    att.file.save(name, ContentFile(data), save=False)
    att.save()
    return att


def test_file_indexed_and_found_only_with_rights(django_capture_on_commit_callbacks):
    unit = UnitFactory()
    entity = unit.entity
    entity.enabled_modules = list(entity.enabled_modules or []) + ["contacts", "search_fulltext"]
    entity.save()
    reader = holder(PositionFactory(unit=unit), "contacts.view")
    stranger = UserFactory()
    c = contact(entity, "Société Alpha")
    with django_capture_on_commit_callbacks(execute=True):
        att = _attach(c, "contrat.txt", "Clause de confidentialité du marché 2026".encode(), "text/plain")
    row = AttachmentText.objects.get(attachment=att)
    assert row.state == "ok" and "marché" in row.text
    hits = s.search(reader, "confidentialité marché")
    assert [h["name"] for h in hits] == ["contrat.txt"] and "confidentialité" in hits[0]["snippet"]
    assert s.search(stranger, "confidentialité") == []


def test_unsupported_and_reindex(django_capture_on_commit_callbacks):
    unit = UnitFactory()
    c = contact(unit.entity, "Beta")
    att = _attach(c, "x.bin", b"\x00\x01", "application/octet-stream")
    assert s.reindex(unit.entity_id) == 1
    assert AttachmentText.objects.get(attachment=att).state == "unsupported"
    assert s.reindex(unit.entity_id) == 0
