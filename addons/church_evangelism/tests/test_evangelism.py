import datetime as dt

import pytest
from django.utils import timezone

from addons.church_evangelism import services as s
from addons.church_evangelism.models import Campaign, FieldContact, Outing, Team, Zone
from modules.church.models import Member
from omni.testing import contact
from omni.vertical_testing import assert_contract, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("church_evangelism", extra=("church", "contacts"))
    t = timezone.localdate()
    w.camp = Campaign.objects.create(entity=w.a, code="PAQ", name="Pâques à Bépanda", start=t - dt.timedelta(days=3),
                                     end=t + dt.timedelta(days=3), goal_contacts=50)
    lead = Member.objects.create(entity=w.a, contact=contact(w.a, "Chef Équipe", kind="person"))
    w.team = Team.objects.create(entity=w.a, campaign=w.camp, name="Équipe A", leader=lead)
    w.zone = Zone.objects.create(entity=w.a, campaign=w.camp, name="Bépanda Omnisport")
    w.out = Outing(entity=w.a, team=w.team, zone=w.zone, date=t)
    s.validate_outing(w.out)
    w.out.save()
    return w


def test_contract(w):
    assert_contract("church_evangelism")


def test_consent_and_visitor(w):
    from omni.core.models import Grant

    Grant.objects.create(user=w.manager, entity=w.a, permission="contacts.add_contact")
    with pytest.raises(Exception, match="RG02"):
        s.validate_contact(FieldContact(entity=w.a, outing=w.out, name="Jean", phone="677"))
    fc = FieldContact(entity=w.a, outing=w.out, name="Jean Tchoupo", phone="677", consent=True, interest="decision")
    s.validate_contact(fc)
    fc.save()
    out = s.to_visitor(fc, w.manager, {})
    assert Member.objects.get(pk=out["member_id"]).status == "visitor"
    assert s.campaign_report(w.camp)["visitors"] == 1
    with pytest.raises(Exception, match="RG01"):
        s.validate_outing(Outing(entity=w.a, team=w.team, zone=w.zone, date=w.camp.end + dt.timedelta(days=9)))
