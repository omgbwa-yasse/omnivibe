import pytest

from addons.quality_documents import services as s
from addons.quality_documents.models import Document, Version
from modules.quality.tests.conftest import co  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_version_circuit_and_reading(co):  # noqa: F811
    d = Document.objects.create(entity=co.ent, code="PR-ACH-01", title="Achats", owner=co.manager, review_months=12)
    d.readers.add(co.alice, co.bob)
    v1 = Version.objects.create(document=d, changes="Création", content="1. Demander trois devis", author=co.buyer)
    assert v1.number == 1
    with pytest.raises(RuleError):
        Version.objects.create(document=d, changes="x", content="y", author=co.buyer)
    with pytest.raises(RuleError):
        s.check(v1, actor=co.buyer)
    s.check(v1, actor=co.verifier)
    with pytest.raises(RuleError):
        s.approve(v1, actor=co.buyer)
    s.approve(v1, actor=co.manager)
    d.refresh_from_db()
    assert d.current == v1 and d.review_due_on
    v1.content = "changé"
    with pytest.raises(RuleError):
        v1.save()
    v1.refresh_from_db()
    assert [x.code for x in s.pending(co.alice, co.ent.id)] == ["PR-ACH-01"]
    s.read(v1, actor=co.alice)
    assert s.pending(co.alice, co.ent.id) == []
    v2 = Version.objects.create(document=d, changes="Seuil", content="Trois devis au-delà de 500 000", author=co.buyer)
    s.check(v2, actor=co.verifier)
    s.approve(v2, actor=co.manager)
    v1.refresh_from_db()
    assert v1.state == "obsolete" and v2.number == 2
    assert len(s.pending(co.alice, co.ent.id)) == 1
