import pytest

from addons.ai_rag import services as s
from addons.search_fulltext.tests.test_search_fulltext import _attach
from omni import ai_tools
from omni.testing import PositionFactory, UnitFactory, UserFactory, contact, holder

pytestmark = pytest.mark.django_db


def test_tool_registered():
    assert ai_tools.get("sources").module == "ai_rag"


def test_sources_numbered_and_filtered(django_capture_on_commit_callbacks):
    unit = UnitFactory()
    entity = unit.entity
    entity.enabled_modules = list(entity.enabled_modules or []) + ["contacts", "search_fulltext", "ai_rag"]
    entity.save()
    reader = holder(PositionFactory(unit=unit), "contacts.view")
    c = contact(entity, "Gamma")
    with django_capture_on_commit_callbacks(execute=True):
        _attach(c, "pv.txt", "Le délai de garantie est de douze mois".encode(), "text/plain")
    out = s.sources(user=reader, entity_id=entity.pk, question="garantie")
    assert out["output"].startswith(s.INSTRUCTIONS) and "[1] pv.txt (contacts)" in out["output"]
    assert "douze mois" in out["sources"][0]["text"]
    assert "No document" in s.sources(user=UserFactory(), entity_id=entity.pk, question="garantie")["output"]
