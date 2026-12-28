import datetime as dt

import pytest
from django.utils import timezone

from addons.church_sunday_school import services as s
from addons.church_sunday_school.models import Child, Monitor, Pickup, SchoolClass, Session
from addons.church_sunday_school.workflows import session_flow
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("church_sunday_school", extra=("church",))
    w.today = timezone.localdate()
    w.cls = SchoolClass.objects.get(entity=w.a, code="brebis")
    w.child = Child(entity=w.a, name="Grâce Mbarga", birth_date=w.today.replace(year=w.today.year - 7),
                    school_class=w.cls, parent_name="Pauline Mbarga", parent_phone="699", allergies="Arachides")
    s.validate_child(w.child)
    w.child.save()
    return w


def test_contract(w):
    assert_contract("church_sunday_school")
    assert_defaults_idempotent("church_sunday_school", w.a)


def test_rg01_age_must_fit_the_class(w):
    with pytest.raises(Exception, match="RG01"):
        s.validate_child(Child(entity=w.a, name="Bébé", birth_date=w.today - dt.timedelta(days=400),
                               school_class=w.cls, parent_name="X", parent_phone="1"))


def test_rg02_monitor_needs_background_check(w):
    with pytest.raises(Exception, match="RG02"):
        s.validate_monitor(Monitor(entity=w.a, school_class=w.cls, background_check=False))


def test_rg03_rg05_secure_check_in_and_out(w):
    p = Pickup(entity=w.a, child=w.child, name="Pauline Mbarga", relationship="Mère")
    s.validate_pickup(p)
    p.save()
    ses = Session.objects.create(entity=w.a, school_class=w.cls, date=w.today, lesson="David et Goliath")
    out = s.check_in(ses, w.manager, {"child_id": w.child.pk})
    assert out["alert"] == "Arachides"
    with pytest.raises(Exception, match="RG05"):
        session_flow.run(ses, "close", actor=w.manager)
    pres = ses.presences.get()
    with pytest.raises(Exception, match="RG04"):
        s.check_out(pres, w.manager, {"code": "000000x"})
    assert s.check_out(pres, w.manager, {"code": p.code})["collected_by"] == "Pauline Mbarga"
    assert session_flow.run(ses, "close", actor=w.manager).status == "closed"
