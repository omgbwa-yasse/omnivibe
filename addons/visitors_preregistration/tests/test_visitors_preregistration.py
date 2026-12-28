import datetime as dt

import pytest
from django.utils import timezone

from addons.visitors_preregistration import services as s
from addons.visitors_preregistration.models import Invitation
from modules.contacts.models.contact import Contact
from modules.visitors.models import VisitorSite
from omni.sector import RuleError
from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_invite_then_arrive_in_one_step(django_capture_on_commit_callbacks):
    ent = EntityFactory()
    site = VisitorSite.objects.create(entity=ent, name="Accueil", address="x")
    host = UserFactory()
    known = Contact.objects.create(entity=ent, kind="person", name="Awa", email="awa@example.org")
    today = timezone.localdate()
    with pytest.raises(RuleError):
        Invitation.objects.create(entity=ent, site=site, host=host, name="X", purpose="x",
                                  expected_on=today - dt.timedelta(days=1))
    inv = Invitation.objects.create(entity=ent, site=site, host=host, name="Awa N.", email="AWA@example.org",
                                    purpose="Signature du contrat", expected_on=today, companions=2)
    assert len(inv.token) > 20 and s.expected(ent.id).count() == 1
    s.arrive_by_code(ent.id, inv.token)
    inv.refresh_from_db()
    assert inv.state == "arrived" and inv.visit.visitor == known and inv.visit.companions == 2
    assert inv.visit.host == host and inv.visit.status == "on_site"
    late = Invitation.objects.create(entity=ent, site=site, host=host, name="Bob", purpose="x",
                                     expected_on=today + dt.timedelta(days=3))
    with pytest.raises(RuleError):
        s.arrive(late)
    assert s.expire(today=today + dt.timedelta(days=4)) == 1
