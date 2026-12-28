import pytest
from django.utils import timezone

from addons.church_volunteers import services as s
from addons.church_volunteers.models import Assignment, Position, Qualification, Swap, Unavailability
from addons.church_volunteers.workflows import swap_flow
from modules.church.models import Member, Service, ServiceType
from omni.testing import contact
from omni.vertical_testing import assert_contract, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("church_volunteers", extra=("church",))
    w.today = timezone.localdate()
    w.pos = Position.objects.get(entity=w.a, code="son")
    w.svc = Service.objects.create(entity=w.a, type=ServiceType.objects.get(entity=w.a, code="dominical"),
                                   date=w.today)
    w.ann = Member.objects.create(entity=w.a, contact=contact(w.a, "Ann Eyong", kind="person"))
    w.ben = Member.objects.create(entity=w.a, contact=contact(w.a, "Ben Tabi", kind="person"))
    return w


def test_contract(w):
    assert_contract("church_volunteers")


def test_rules_and_swap(w):
    with pytest.raises(Exception, match="RG01"):
        s.validate_assignment(Assignment(entity=w.a, service=w.svc, position=w.pos, member=w.ann))
    for m in (w.ann, w.ben):
        Qualification.objects.create(entity=w.a, member=m, position=w.pos, since=w.today)
    a = Assignment(entity=w.a, service=w.svc, position=w.pos, member=w.ann)
    s.validate_assignment(a)
    a.save()
    with pytest.raises(Exception, match="RG03"):
        s.validate_assignment(Assignment(entity=w.a, service=w.svc, position=w.pos, member=w.ann))
    Unavailability.objects.create(entity=w.a, member=w.ben, start=w.today, end=w.today)
    with pytest.raises(Exception, match="RG02"):
        s.validate_swap(Swap(entity=w.a, assignment=a, replacement=w.ben))
    Unavailability.objects.all().delete()
    sw = Swap(entity=w.a, assignment=a, replacement=w.ben)
    s.validate_swap(sw)
    sw.save()
    swap_flow.run(sw, "accept", actor=w.manager)
    assert Assignment.objects.get(pk=a.pk).member_id == w.ben.pk
    assert s.staffing(w.svc)[0]["position"]
