"""Module 33 — core flows: punches and day computation, leave with balances and approvals, adjustments (SoD3),
accrual, period closing, API rights and confidentiality."""
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.attendance import defaults
from modules.attendance.models import AbsenceType, AttendanceDay, AttendancePeriod, BalanceMovement, LeaveRequest
from modules.attendance.services import balance, compute, leave, period, punch
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .conftest import api_as

TODAY = timezone.localdate()


def next_workday(offset: int) -> dt.date:
    d = TODAY + dt.timedelta(days=offset)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def last_workday_before_today() -> dt.date:
    d = TODAY - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def cp(company) -> AbsenceType:
    return AbsenceType.objects.get(entity=company.hq, code="CP")


def credit(company, employee, days="20", on=None):
    mv = balance.adjust(actor=company.manager, employee=employee, absence_type=cp(company), days=Decimal(days),
                        reason="reprise", kind=BalanceMovement.Kind.INITIAL,
                        on=on or next_workday(30))
    if not mv.approved:
        balance.approve_adjustment(actor=company.officer, movement=mv)


def test_t11_defaults_idempotent(company):
    assert AbsenceType.objects.filter(entity=company.hq, code="CP").exists()
    assert not any(defaults.install(company.hq.pk).values())


def test_f01_punch_and_day(company):
    day = last_workday_before_today()
    start = timezone.make_aware(dt.datetime.combine(day, dt.time(8, 0)))
    punch.punch(actor=company.manager, employee=company.alice, at=start, direction="in")
    punch.punch(actor=company.manager, employee=company.alice, at=start + dt.timedelta(hours=9), direction="out")
    compute.compute_day(company.alice, day)
    d = AttendanceDay.objects.get(employee=company.alice, date=day)
    assert (d.worked_minutes, d.overtime_minutes) == (480, 0)      # RG31: 9 h of presence, 1 h of planned break


def test_f09_leave_two_levels_and_balance(company):
    e = company.alice
    credit(company, e)
    start = next_workday(30)
    req, _w = leave.create_request(actor=company.alice_user, employee=e,
                                   data={"absence_type": cp(company), "starts_on": start, "ends_on": start})
    assert req.days == Decimal("1") and req.status == LeaveRequest.Status.SUBMITTED
    # SoD: one cannot approve one's own request.
    with pytest.raises((PermissionDenied, InvalidTransition, ValidationError)):
        leave.approve(actor=company.alice_user, req=req)
    req = leave.approve(actor=company.fin_line, req=req)
    if leave.needs_hr(req):
        assert req.status == LeaveRequest.Status.MANAGER_APPROVED
        req = leave.approve(actor=company.hr2, req=req)
    assert req.status == LeaveRequest.Status.APPROVED
    assert balance.available(e, cp(company), start) == Decimal("19")
    req = leave.cancel(actor=company.manager, req=req, reason="report")
    assert balance.available(e, cp(company), start) == Decimal("20")


def test_rg_overlap_and_insufficient_balance(company):
    e = company.alice
    credit(company, e, "1")
    start = next_workday(30)
    leave.create_request(actor=company.alice_user, employee=e,
                         data={"absence_type": cp(company), "starts_on": start, "ends_on": start})
    with pytest.raises(ValidationError):
        leave.create_request(actor=company.alice_user, employee=e,
                             data={"absence_type": cp(company), "starts_on": start, "ends_on": start})
    later = next_workday(60)
    with pytest.raises(ValidationError):
        leave.create_request(actor=company.alice_user, employee=e,
                             data={"absence_type": cp(company), "starts_on": later,
                                   "ends_on": later + dt.timedelta(days=14)})


def test_sod3_big_adjustment_needs_second_person(company):
    mv = balance.adjust(actor=company.officer, employee=company.alice, absence_type=cp(company),
                        days=Decimal("30"), reason="erreur")
    assert not mv.approved
    with pytest.raises(ValidationError):
        balance.approve_adjustment(actor=company.officer, movement=mv)
    assert balance.approve_adjustment(actor=company.manager, movement=mv).approved


def test_f17_close_refused_with_open_anomaly(company):
    day = last_workday_before_today()
    punch.punch(actor=company.manager, employee=company.alice,
                at=timezone.make_aware(dt.datetime.combine(day, dt.time(8, 0))), direction="in")
    compute.compute_day(company.alice, day)
    p = period.period_for(company.hq.pk, day)
    if p.ends_on >= TODAY:
        p.ends_on = TODAY - dt.timedelta(days=1)  # make the test independent from the day of the month
        p.save(update_fields=["ends_on"])
    with pytest.raises(ValidationError):
        period.close_period(actor=company.manager, period=p, force_reason="test")
    assert AttendancePeriod.objects.get(pk=p.pk).status == "open"


def test_api_me_and_isolation(company):
    r = api_as(company.alice_user).get("/api/v1/attendance/me", {"entity": company.hq.pk})
    assert r.status_code == 200 and r.json()["employee"]["id"] == str(company.alice.pk)
    r = api_as(company.outsider).get(f"/api/v1/attendance/employees/{company.alice.pk}/days",
                                     {"entity": company.hq.pk})
    assert r.status_code in (403, 404)
    r = api_as(company.bob_user).get(f"/api/v1/attendance/employees/{company.alice.pk}/days")
    assert r.status_code == 404


def test_api_leave_flow(company):
    credit(company, company.alice)
    start = next_workday(30)
    client = api_as(company.alice_user)
    r = client.post("/api/v1/attendance/requests", {"entity_id": company.hq.pk, "absence_type_id": str(cp(company).pk),
                                                    "starts_on": str(start), "ends_on": str(start)}, format="json")
    assert r.status_code == 201, r.json()
    rid = r.json()["id"]
    r = api_as(company.fin_line).get("/api/v1/attendance/requests", {"entity": company.hq.pk, "scope": "to_approve"})
    assert r.status_code == 200 and rid in [x["id"] for x in r.json()["data"]]
    r = api_as(company.fin_line).post(f"/api/v1/attendance/requests/{rid}/approve", {}, format="json")
    assert r.status_code == 200


def test_confidential_reason_masked(company):
    mal = AbsenceType.objects.filter(entity=company.hq, confidential=True).first()
    if mal is None:
        pytest.skip("no confidential type in the pack")
    start = next_workday(10)
    req, _w = leave.create_request(actor=company.manager, employee=company.alice,
                                   data={"absence_type": mal, "starts_on": start, "ends_on": start,
                                         "reason": "diagnostic"})
    r = api_as(company.fin_line).get(f"/api/v1/attendance/requests/{req.pk}")
    assert r.status_code == 200 and r.json().get("reason") != "diagnostic"
