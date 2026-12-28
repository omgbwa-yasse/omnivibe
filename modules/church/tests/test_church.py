"""Module 145: membership cycle, households, registers, attendance, gifts and pledges, statements."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.church import services as s
from modules.church.models import (
    Contribution,
    Fund,
    Group,
    GroupKind,
    GroupMembership,
    Household,
    Member,
    Pledge,
    SacramentRecord,
    SacramentType,
    Service,
    ServiceType,
)
from modules.church.workflows import gift_flow, member_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_dashboard, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("church")
    w.today = timezone.localdate()
    w.home = Household.objects.create(entity=w.a, name="Famille Mbarga")
    w.jean = Member.objects.create(
        entity=w.a,
        contact=contact(w.a, "Jean Mbarga", kind="person"),
        household=w.home,
        household_role="head",
        birth_date=dt.date(1980, 3, 1),
        sex="m",
    )
    w.marie = Member.objects.create(
        entity=w.a,
        contact=contact(w.a, "Marie Mbarga", kind="person"),
        household=w.home,
        household_role="spouse",
        birth_date=dt.date(1984, 6, 1),
        sex="f",
    )
    return w


def record(w, code, member, **kw):
    r = SacramentRecord(
        entity=w.a,
        type=SacramentType.objects.get(entity=w.a, code=code),
        member=member,
        date=w.today,
        officiant="Pasteur Ndi",
        **kw,
    )
    s.validate_sacrament(r)
    r.save()
    return r


def gift(w, fund, amount, member=None, **kw):
    g = Contribution(
        entity=w.a,
        fund=Fund.objects.get(entity=w.a, code=fund),
        member=member,
        date=w.today,
        amount=Decimal(amount),
        **kw,
    )
    s.validate_gift(g)
    g.save()
    return g


def test_contract_defaults_dashboard(w):
    assert_contract("church")
    assert_defaults_idempotent("church", w.a)
    assert_dashboard("church")


def test_rg01_one_record_and_one_head(w):
    with pytest.raises(Exception, match="RG01"):
        s.validate_member(Member(entity=w.a, contact=w.jean.contact))
    with pytest.raises(Exception, match="RG01"):
        s.validate_member(
            Member(entity=w.a, contact=contact(w.a, "Paul", kind="person"), household=w.home, household_role="head")
        )


def test_rg02_rg03_admission_and_departure(w, settings):
    from omni.core.settings import set_setting

    set_setting("church", "membership.require_baptism", True, actor=w.manager, target_id=w.a.pk)
    with pytest.raises(Exception, match="RG02"):
        member_flow.run(w.jean, "admit", actor=w.manager)
    record(w, "bapteme", w.jean)
    jean = member_flow.run(w.jean, "admit", actor=w.manager)
    assert jean.status == "member" and jean.number.startswith("MBR-") and jean.joined_on == w.today
    assert s.attestation(jean)["number"] == jean.number
    grp = Group.objects.create(
        entity=w.a, code="CH", name="Chorale", kind=GroupKind.objects.get(entity=w.a, code="chorale")
    )
    GroupMembership.objects.create(entity=w.a, group=grp, member=jean, joined_on=w.today)
    member_flow.run(jean, "transfer", actor=w.manager, data={"reason": "Mutation à Douala"})
    assert GroupMembership.objects.get(member=jean).left_on == w.today


def test_rg04_registers(w):
    bap = record(w, "bapteme", w.jean)
    assert bap.number.startswith(f"BAP-{w.today.year}-")
    with pytest.raises(Exception, match="RG04"):
        record(w, "bapteme", w.jean)
    with pytest.raises(Exception, match="RG04"):
        record(w, "mariage", w.jean)
    mar = record(w, "mariage", w.jean, spouse=w.marie)
    assert s.certificate(mar)["spouse"] == "Marie Mbarga"
    bap.date = w.today - dt.timedelta(days=1)
    with pytest.raises(Exception, match="RG04"):
        s.validate_sacrament(bap)


def test_rg06_rg07_gifts_pledges_and_statement(w):
    svc = Service.objects.create(
        entity=w.a,
        type=ServiceType.objects.get(entity=w.a, code="dominical"),
        date=w.today,
        men=40,
        women=60,
        children=30,
    )
    with pytest.raises(Exception, match="RG06"):
        gift(w, "dime", "5000")
    gift(w, "dime", "50000", member=w.jean, service=svc)
    gift(w, "offrande", "12500", service=svc)
    assert Service.objects.get(pk=svc.pk).collected == Decimal("62500.00")
    pledge = Pledge.objects.create(
        entity=w.a,
        member=w.jean,
        fund=Fund.objects.get(entity=w.a, code="construction"),
        amount=Decimal("100000"),
        start=w.today,
        end=w.today + dt.timedelta(days=90),
    )
    g = gift(w, "construction", "40000", member=w.jean, pledge=pledge)
    assert s.pledge_progress(Pledge.objects.get(pk=pledge.pk))["percent"] == "40.0"
    gift_flow.run(g, "cancel", actor=w.manager, data={"reason": "Erreur de saisie"})
    assert Pledge.objects.get(pk=pledge.pk).paid == Decimal("0")
    st = s.giving_statement(w.jean)
    assert Decimal(st["total"]) == 50000 and st["funds"][0]["fund"] == "Dîme"
    with pytest.raises(Exception, match="RG07"):
        gift(w, "construction", "1000", member=w.marie, pledge=pledge)


def test_attendance_and_absentees(w):
    Member.objects.filter(pk__in=[w.jean.pk, w.marie.pk]).update(status="member")
    svc = Service.objects.create(entity=w.a, type=ServiceType.objects.get(entity=w.a, code="dominical"), date=w.today)
    assert s.mark_attendance(svc, w.manager, {"member_ids": [w.jean.pk]})["present"] == 1
    assert [a["member_id"] for a in s.absentees(entity_id=w.a.pk)] == [w.marie.pk]


def test_api_and_isolation(w):
    body = {
        "entity_id": w.a.pk,
        "fund_id": Fund.objects.get(entity=w.a, code="offrande").pk,
        "date": w.today.isoformat(),
        "amount": "2000",
    }
    r = w.api.post("/api/v1/church/gifts", body, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["number"].startswith("REC-")
    assert w.api_b.get("/api/v1/church/members").json()["total"] == 0
