import pytest

from addons.visitors_badges import services as s
from addons.visitors_badges.models import Badge
from modules.contacts.models.contact import Contact
from modules.visitors.models import Visit, VisitorSite
from omni.sector import RuleError
from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_badge_issued_printed_and_scanned(monkeypatch):
    monkeypatch.setattr(s, "is_enabled", lambda *a: True)
    ent = EntityFactory()
    site = VisitorSite.objects.create(entity=ent, name="Accueil", address="x")
    host = UserFactory()
    a = Contact.objects.create(entity=ent, kind="person", name="Awa")
    b = Contact.objects.create(entity=ent, kind="person", name="Bob")
    v1 = Visit.objects.create(entity=ent, site=site, visitor=a, host=host, purpose="RDV")
    v2 = Visit.objects.create(entity=ent, site=site, visitor=b, host=host, purpose="RDV")
    v1.refresh_from_db(); v2.refresh_from_db()
    assert (v1.badge_number, v2.badge_number) == ("V-001", "V-002")
    badge = Badge.objects.get(visit=v1)
    html = s.render(badge)
    assert "<svg" in html and "Awa" in html and "V-001" in html
    s.scan(ent.id, badge.token)
    v1.refresh_from_db()
    assert v1.status == "checked_out"
    with pytest.raises(RuleError):
        s.scan(ent.id, badge.token)
