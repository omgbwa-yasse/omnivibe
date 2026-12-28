"""Module 145 v0.2 (from ChurchWave): integration paths, cells, order of service, appointments, campaigns,
transfer between churches, testimonies."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.church import services as s
from modules.church.models import (
    Appointment,
    Campaign,
    CellReport,
    ChurchTransfer,
    Contribution,
    Fund,
    Group,
    GroupKind,
    Member,
    StepProgress,
)
from omni.core.models import Grant
from omni.testing import EntityFactory, contact
from omni.vertical_testing import assert_contract, assert_dashboard, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("church")
    w.today = timezone.localdate()
    w.visitor = Member.objects.create(entity=w.a, contact=contact(w.a, "Brice Kamga", kind="person"))
    return w


def test_contract(w):
    assert_contract("church")
    assert_dashboard("church")


def test_rg13_integration_path_turns_a_visitor_into_a_regular(w):
    out = s.start_path(w.visitor, w.manager, {})
    assert out["steps"] == 5
    with pytest.raises(Exception, match="RG13"):
        s.start_path(w.visitor, w.manager, {})
    for sp in StepProgress.objects.filter(enrollment_id=out["enrollment_id"]):
        s.complete_step(sp, w.manager, {})
    assert Member.objects.get(pk=w.visitor.pk).status == "regular"


def test_rg15_cell_reports_only_for_cells(w):
    choir = Group.objects.create(entity=w.a, code="CHO", name="Chorale", kind=GroupKind.objects.get(entity=w.a,
                                                                                                   code="chorale"))
    with pytest.raises(Exception, match="RG15"):
        s.validate_cell_report(CellReport(entity=w.a, group=choir, date=w.today))
    cell = Group.objects.create(entity=w.a, code="CEL", name="Cellule Makepe",
                                kind=GroupKind.objects.get(entity=w.a, code="cellule"))
    r = CellReport(entity=w.a, group=cell, date=w.today, present=9, guests=2, decisions=1)
    s.validate_cell_report(r)
    r.save()
    assert s.cell_summary(entity_id=w.a.pk)[0]["guests"] == 2


def test_rg16_no_double_booking_of_the_pastor(w):
    at = timezone.now() + dt.timedelta(days=1)
    a = Appointment(entity=w.a, pastor=w.manager, member=w.visitor, starts_at=at, reason="Conseil")
    s.validate_appointment(a)
    a.save()
    with pytest.raises(Exception, match="RG16"):
        s.validate_appointment(Appointment(entity=w.a, pastor=w.manager, member=w.visitor,
                                           starts_at=at + dt.timedelta(minutes=15), reason="Autre"))


def test_rg14_campaign_progress(w):
    fund = Fund.objects.get(entity=w.a, code="construction")
    c = Campaign.objects.create(entity=w.a, code="TEMPLE", name="Nouveau temple", fund=fund, goal=Decimal("1000000"),
                                start=w.today, end=w.today + dt.timedelta(days=90))
    g = Contribution(entity=w.a, fund=fund, campaign=c, date=w.today, amount=Decimal("250000"))
    s.validate_gift(g)
    g.save()
    assert s.campaign_progress(Campaign.objects.get(pk=c.pk))["percent"] == "25.0"
    with pytest.raises(Exception, match="RG14"):
        s.validate_gift(Contribution(entity=w.a, fund=Fund.objects.get(entity=w.a, code="dime"), campaign=c,
                                     member=w.visitor, date=w.today, amount=Decimal("1")))


def test_rg18_transfer_to_another_church(w):
    other = EntityFactory(name="Église de Bafoussam")
    for p in ("church.add_member", "contacts.add_contact", "contacts.view_contact"):
        Grant.objects.create(user=w.manager, entity=other, permission=p)
    out = s.transfer_to_church(w.visitor, w.manager, {"entity_id": other.pk})
    new = Member.objects.get(pk=out["new_member_id"])
    assert new.entity_id == other.pk and new.status == "regular" and new.previous_church
    assert Member.objects.get(pk=w.visitor.pk).status == "transferred"
    assert ChurchTransfer.objects.filter(member=w.visitor).exists()
