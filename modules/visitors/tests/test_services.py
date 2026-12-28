import datetime as dt

import pytest
from django.db import transaction
from django.utils import timezone

from modules.contacts.models.contact import Contact
from modules.visitors import services as s
from modules.visitors.models import Visit, VisitorSite
from omni.core.errors import InvalidTransition
from omni.sector import RuleError
from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def desk(db):
    ent = EntityFactory()
    site = VisitorSite.objects.create(entity=ent, name="Hôtel de ville", address="Bonanjo")
    host = UserFactory()
    awa = Contact.objects.create(entity=ent, kind="person", name="Awa Ndiaye")
    firm = Contact.objects.create(entity=ent, kind="company", name="BTP Sarl")
    return ent, site, host, awa, firm


def test_visit_lifecycle(desk, django_capture_on_commit_callbacks):
    ent, site, host, awa, firm = desk
    with django_capture_on_commit_callbacks(execute=True):
        v = Visit.objects.create(entity=ent, site=site, visitor=awa, company=firm, host=host, purpose="Permis",
                                 badge_number="12")
    assert v.visitor_name == "Awa Ndiaye" and v.visitor_company == "BTP Sarl"
    with pytest.raises(RuleError, match="already on site"):
        Visit.objects.create(entity=ent, site=site, visitor=awa, host=host, purpose="Bis")
    assert list(s.on_site(ent.id)) == [v]
    with pytest.raises(RuleError):
        site.is_active = False
        site.save()
    s.checkout(v)
    assert v.status == "checked_out" and v.departed_at >= v.arrived_at and not list(s.on_site(ent.id))
    with pytest.raises(InvalidTransition):
        s.deny(v, reason="x")
    with pytest.raises(RuleError), transaction.atomic():
        v.delete()


def test_deny_needs_reason_and_anonymise(desk):
    ent, site, host, awa, firm = desk
    v = Visit.objects.create(entity=ent, site=site, visitor=awa, host=host, purpose="Livraison", id_number="123",
                             arrived_at=timezone.now() - dt.timedelta(days=500))
    with pytest.raises(RuleError):
        s.deny(v, reason="")
    s.deny(v, reason="Pas de rendez-vous")
    assert s.anonymise() == 1
    v.refresh_from_db()
    assert v.anonymized_at and v.visitor_name == "" and v.id_number == "" and v.status == "denied"
    with pytest.raises(RuleError):
        Visit.objects.create(entity=ent, site=site, visitor=firm, host=host, purpose="x")   # company ≠ person

