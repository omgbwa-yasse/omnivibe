"""Module 33 — remaining flows: holidays (F02), absence types (F06, RG06), accrual (F07), overtime (F14),
timesheets (F16), attachments (F12), delegation (F13), collective absences (F18), iCalendar and CSV import (F20)."""
import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.attendance.models import (
    AbsenceType,
    BalanceMovement,
    Holiday,
    LeaveRequest,
    OvertimeEntry,
    OvertimeRule,
    Punch,
)
from modules.attendance.services import balance, leave, overtime, period
from modules.attendance.services.schedule import delete_holiday, generate_holidays, save_holiday
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .conftest import api_as
from .test_smoke import cp, credit, next_workday

TODAY = timezone.localdate()


# ── F02 holidays ────────────────────────────────────────────────────────────────────────────
def test_f02_generate_is_idempotent_and_manual_holiday(company):
    year = TODAY.year + 1
    first = generate_holidays(company.hq.pk, year)
    assert first > 0 and generate_holidays(company.hq.pk, year) == 0
    h = save_holiday(actor=company.manager, entity_id=company.hq.pk, date=dt.date(year, 3, 3), name="Fête locale")
    assert Holiday.objects.filter(pk=h.pk, from_pack=False).exists()
    delete_holiday(actor=company.manager, holiday=h)
    assert not Holiday.objects.filter(pk=h.pk).exists()


def test_f02_holiday_needs_reference_right(company):
    with pytest.raises((PermissionDenied, InvalidTransition, ValidationError)):
        save_holiday(actor=company.alice_user, entity_id=company.hq.pk, date=TODAY, name="x")


# ── F06 absence types ───────────────────────────────────────────────────────────────────────
def test_f06_rg06_used_type_behaviour_locked(company):
    credit(company, company.alice)
    start = next_workday(30)
    leave.create_request(actor=company.alice_user, employee=company.alice,
                         data={"absence_type": cp(company), "starts_on": start, "ends_on": start})
    client = api_as(company.manager)
    r = client.patch(f"/api/v1/attendance/absence-types/{cp(company).pk}", {"deducts_balance": False}, format="json")
    assert r.status_code == 422
    r = client.patch(f"/api/v1/attendance/absence-types/{cp(company).pk}", {"color": "#000000"}, format="json")
    assert r.status_code == 200
    r = client.delete(f"/api/v1/attendance/absence-types/{cp(company).pk}")
    assert r.status_code == 422


# ── F07 accrual ─────────────────────────────────────────────────────────────────────────────
def test_f07_monthly_accrual_idempotent(company):
    prev = TODAY.replace(day=1) - dt.timedelta(days=1)
    n = balance.accrue_month(company.hq.pk, prev.year, prev.month)
    assert n > 0
    assert balance.accrue_month(company.hq.pk, prev.year, prev.month) == 0
    mv = BalanceMovement.objects.filter(balance__employee=company.alice, kind="accrual").first()
    assert mv is not None and mv.days > 0


# ── F14 overtime ────────────────────────────────────────────────────────────────────────────
def _overtime(company, employee):
    rule = OvertimeRule.objects.filter(entity=company.hq).first() or OvertimeRule.objects.create(
        entity=company.hq, code="HS1", name="Heures sup.")
    day = TODAY - dt.timedelta(days=1)
    return OvertimeEntry.objects.create(entity=company.hq, employee=employee, date=day, rule=rule, minutes=90)


def test_f14_overtime_decisions_and_sod(company):
    entry = _overtime(company, company.alice)
    with pytest.raises((PermissionDenied, InvalidTransition, ValidationError)):
        overtime.decide(actor=company.alice_user, entry=entry, decision="approve")
    with pytest.raises(ValidationError):
        overtime.decide(actor=company.fin_line, entry=entry, decision="reject")       # a reason is required
    assert overtime.decide(actor=company.fin_line, entry=entry, decision="approve").status == "approved"
    with pytest.raises((PermissionDenied, InvalidTransition, ValidationError)):
        overtime.decide(actor=company.fin_line, entry=entry, decision="reject", note="non")


def test_f15_bank_refused_when_disabled(company):
    entry = _overtime(company, company.alice)
    with pytest.raises(ValidationError):
        overtime.decide(actor=company.fin_line, entry=entry, decision="bank")


# ── F16 timesheets ──────────────────────────────────────────────────────────────────────────
def test_f16_timesheet_validation(company):
    p = period.period_for(company.hq.pk, TODAY)
    ts = period.timesheet(company.carol, p)
    ts = period.validate_timesheet(actor=company.manager, ts=ts)
    assert ts.status == "validated"
    with pytest.raises((PermissionDenied, InvalidTransition, ValidationError)):
        period.validate_timesheet(actor=company.manager, ts=ts)


# ── F12 attachments ─────────────────────────────────────────────────────────────────────────
def test_f12_attachment_checked_on_content(company):
    credit(company, company.alice)
    start = next_workday(30)
    req, _w = leave.create_request(actor=company.alice_user, employee=company.alice,
                                   data={"absence_type": cp(company), "starts_on": start, "ends_on": start})
    fake = SimpleUploadedFile("x.pdf", b"MZ not a pdf", content_type="application/pdf")
    with pytest.raises(ValidationError):
        leave.attach(actor=company.alice_user, req=req, upload=fake)
    good = SimpleUploadedFile("x.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    assert leave.attach(actor=company.alice_user, req=req, upload=good).attachment


# ── F13 delegation ──────────────────────────────────────────────────────────────────────────
def test_f13_delegate_can_approve(company):
    credit(company, company.alice)
    leave.delegate(actor=company.fin_line, entity_id=company.hq.pk, delegate_id=company.bob_user.pk,
                   starts_on=TODAY, ends_on=TODAY + dt.timedelta(days=5))
    start = next_workday(30)
    req, _w = leave.create_request(actor=company.alice_user, employee=company.alice,
                                   data={"absence_type": cp(company), "starts_on": start, "ends_on": start})
    assert leave.can_approve(company.bob_user, req)
    with pytest.raises(ValidationError):
        leave.delegate(actor=company.fin_line, entity_id=company.hq.pk, delegate_id=company.fin_line.pk,
                       starts_on=TODAY, ends_on=TODAY)


# ── F18 collective absence ──────────────────────────────────────────────────────────────────
def test_f18_collective_reports_failures_without_blocking(company):
    anp = AbsenceType.objects.get(entity=company.hq, code="ANP")
    start = next_workday(40)
    out = leave.collective(actor=company.manager, employees=[company.alice, company.carol], absence_type=anp,
                           starts_on=start, ends_on=start, reason="Inventaire")
    assert out["created"] == 2 and not out["errors"]
    assert LeaveRequest.objects.filter(collective_key=out["key"], status="approved").count() == 2
    again = leave.collective(actor=company.manager, employees=[company.alice], absence_type=anp,
                             starts_on=start, ends_on=start, reason="doublon")
    assert again["created"] == 0 and len(again["errors"]) == 1


# ── F20 interoperability ────────────────────────────────────────────────────────────────────
def test_f20_ics_export(company):
    anp = AbsenceType.objects.get(entity=company.hq, code="ANP")
    start = next_workday(40)
    leave.collective(actor=company.manager, employees=[company.alice], absence_type=anp, starts_on=start,
                     ends_on=start, reason="x")
    r = api_as(company.manager).get("/api/v1/attendance/export", {"entity": company.hq.pk, "as": "ics",
                                                                   "from": str(start), "to": str(start)})
    body = r.content.decode()
    assert r.status_code == 200 and body.startswith("BEGIN:VCALENDAR") and f"DTSTART;VALUE=DATE:{start:%Y%m%d}" in body


def test_f20_csv_import_simulation_then_real(company):
    day = TODAY - dt.timedelta(days=1)
    csv = (f"matricule;date;sens\n{company.alice.number};{day} 08:00;entree\n"
           f"{company.alice.number};{day} 17:00;sortie\nINCONNU;{day} 08:00;in\n")
    client = api_as(company.manager)

    def send(dry):
        f = SimpleUploadedFile("p.csv", csv.encode(), content_type="text/csv")
        return client.post("/api/v1/attendance/import/punches",
                           {"entity_id": company.hq.pk, "file": f, "dry_run": dry}, format="multipart")

    r = send("true")
    assert r.status_code == 200, r.content
    assert r.json()["created"] == 2 and len(r.json()["errors"]) == 1
    assert not Punch.objects.filter(employee=company.alice, source="import").exists()
    r = send("false")
    assert Punch.objects.filter(employee=company.alice, source="import").count() == 2


def test_f20_import_needs_right(company):
    f = SimpleUploadedFile("p.csv", b"a;b;c\n", content_type="text/csv")
    r = api_as(company.alice_user).post("/api/v1/attendance/import/punches",
                                        {"entity_id": company.hq.pk, "file": f}, format="multipart")
    assert r.status_code == 403



# ── F01 / F06 creation through the API (screens of the configuration page) ─────────────────
def test_f01_f06_create_schedule_and_type(company):
    client = api_as(company.manager)
    slots = [{"week": 0, "weekday": d, "starts_at": "07:30", "ends_at": "15:30", "break_minutes": 30} for d in range(5)]
    r = client.post("/api/v1/attendance/schedules", {"entity_id": company.hq.pk, "code": "MAT", "name": "Matin",
                                                     "kind": "fixed", "cycle_weeks": 1, "slots": slots}, format="json")
    assert r.status_code == 201, r.json()
    assert r.json()["weekly_minutes"] == 5 * 450
    r = client.post("/api/v1/attendance/absence-types", {"entity_id": company.hq.pk, "code": "DEM",
                                                         "name": "Déménagement", "unit": "day", "paid": True},
                    format="json")
    assert r.status_code == 201, r.json()
    r = api_as(company.alice_user).post("/api/v1/attendance/absence-types",
                                        {"entity_id": company.hq.pk, "code": "X", "name": "X"}, format="json")
    assert r.status_code == 403


def test_f20_balances_import_simulation_sod3_and_errors(company):
    start = next_workday(30)
    csv = (f"matricule;type;jours;date\n{company.alice.number};CP;3;{start}\n"
           f"{company.carol.number};CP;25;{start}\n{company.alice.number};XX;1;\n")
    client = api_as(company.manager)

    def send(dry):
        f = SimpleUploadedFile("s.csv", csv.encode(), content_type="text/csv")
        return client.post("/api/v1/attendance/import/balances",
                           {"entity_id": company.hq.pk, "file": f, "dry_run": dry}, format="multipart")

    r = send("true")
    assert r.status_code == 200, r.content
    assert r.json()["created"] == 2 and len(r.json()["errors"]) == 1
    assert balance.available(company.alice, cp(company), start) == 0
    r = send("false").json()
    assert r["pending"] == 1                                   # 25 days > P13: waits for a second person
    assert balance.available(company.alice, cp(company), start) == 3
    assert balance.available(company.carol, cp(company), start) == 0


def test_f01_cyclic_and_flexible_schedules(company):
    client = api_as(company.manager)
    slots = [{"week": w, "weekday": d, "starts_at": "06:00", "ends_at": "14:00", "break_minutes": 0}
             for w, days in ((0, range(5)), (1, range(3))) for d in days]
    r = client.post("/api/v1/attendance/schedules", {"entity_id": company.hq.pk, "code": "ROT", "name": "Rotation",
                                                     "kind": "cyclic", "cycle_weeks": 2,
                                                     "cycle_start": str(TODAY), "slots": slots}, format="json")
    assert r.status_code == 201, r.json()
    assert len(r.json()["slots"]) == 8
    r = client.post("/api/v1/attendance/schedules", {"entity_id": company.hq.pk, "code": "FLX", "name": "Flexible",
                                                     "kind": "flexible", "cycle_weeks": 1,
                                                     "flexible_weekly_minutes": 2100, "slots": []}, format="json")
    assert r.status_code == 201, r.json()
