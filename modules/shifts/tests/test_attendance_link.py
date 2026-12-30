"""RG05 of module 33 — published shifts rule the attendance days; F25 — attendance sheet of the line manager."""
import datetime as dt

from django.utils import timezone

from modules.attendance import permissions as A
from modules.attendance.models import Anomaly, AttendanceDay, Correction, Punch
from modules.attendance.services.compute import compute_day
from modules.attendance.services.punch import punch
from modules.attendance.services.schedule import planned
from modules.shifts.models import Shift, ShiftType
from modules.shifts.services import roster

from .conftest import api_as

TODAY = timezone.localdate()
MONDAY = TODAY - dt.timedelta(days=TODAY.weekday() + 14)       # two weeks ago: every day is past
URL = "/api/v1/attendance/sheet"


def at(day, hour, minute=0):
    return timezone.make_aware(dt.datetime.combine(day, dt.time(hour, minute)))


def plan(w, employee, *days, code="N", publish=True):
    r = roster.create_roster(actor=w.planner, entity_id=w.hq.pk, unit_id=w.finance.pk, starts_on=MONDAY,
                             ends_on=MONDAY + dt.timedelta(days=6))
    for day in days:
        roster.add_shift(actor=w.planner, roster=r, employee=employee, date=day,
                         shift_type=ShiftType.objects.get(entity=w.hq, code=code))
    return roster.publish(actor=w.hrm, roster=r) if publish else r


def work(w, employee, start, end):
    for moment, direction in ((start, "in"), (end, "out")):
        punch(actor=w.manager, employee=employee, at=moment, direction=direction, source="manual", note="x")


def test_a_published_night_shift_replaces_the_schedule(world, django_capture_on_commit_callbacks):
    w = world
    draft = plan(w, w.alice, MONDAY, publish=False)
    assert planned(w.alice, MONDAY)["shifts"] is None                    # a draft changes nothing
    roster.publish(actor=w.hrm, roster=draft)
    s = Shift.objects.get()
    with django_capture_on_commit_callbacks(execute=True):
        work(w, w.alice, s.starts_at + dt.timedelta(minutes=30), s.ends_at)
    day = AttendanceDay.objects.get(employee=w.alice, date=MONDAY)
    assert (day.planned_minutes, day.late_minutes, day.early_minutes, day.status) == (s.minutes, 30, 0, "present")
    assert Punch.objects.filter(day=MONDAY).count() == 2                  # the morning departure is Monday's
    assert compute_day(w.alice, MONDAY + dt.timedelta(days=1)).status == "rest"
    assert planned(w.carol, MONDAY)["shifts"] is None                     # not in the roster: her schedule applies


def test_a_shift_at_midnight_and_a_running_night(world, monkeypatch):
    w = world
    r = plan(w, w.alice, publish=False)
    tuesday = MONDAY + dt.timedelta(days=1)
    roster.add_shift(actor=w.planner, roster=r, employee=w.alice, date=tuesday, starts_at=dt.time(0),
                     ends_at=dt.time(8))
    roster.add_shift(actor=w.planner, roster=r, employee=w.alice, date=MONDAY + dt.timedelta(days=3),
                     shift_type=ShiftType.objects.get(entity=w.hq, code="N"))
    roster.publish(actor=w.hrm, roster=r)
    work(w, w.alice, at(MONDAY, 23, 50), at(tuesday, 8))
    assert set(Punch.objects.values_list("day", flat=True)) == {tuesday}
    assert compute_day(w.alice, tuesday).late_minutes == 0
    night = Shift.objects.get(date=MONDAY + dt.timedelta(days=3))
    punch(actor=w.manager, employee=w.alice, at=night.starts_at, direction="in", source="manual", note="x")
    after = night.ends_at + dt.timedelta(minutes=5)
    monkeypatch.setattr(timezone, "now", lambda: night.ends_at - dt.timedelta(hours=2))
    compute_day(w.alice, night.date)
    assert not Anomaly.objects.filter(date=night.date, status="open").exists()
    monkeypatch.setattr(timezone, "now", lambda: after)
    compute_day(w.alice, night.date)
    assert Anomaly.objects.get(date=night.date, status="open").kind == "missing_punch"


def test_late_publication_and_cancelled_shift_recompute(world, django_capture_on_commit_callbacks):
    w = world
    assert compute_day(w.alice, MONDAY).status == "absent"
    with django_capture_on_commit_callbacks(execute=True):
        plan(w, w.alice, MONDAY + dt.timedelta(days=2))
    assert AttendanceDay.objects.get(employee=w.alice, date=MONDAY).status == "rest"
    s = Shift.objects.get()
    assert AttendanceDay.objects.get(employee=w.alice, date=s.date).status == "absent"
    with django_capture_on_commit_callbacks(execute=True):
        roster.cancel_shift(actor=w.planner, shift=s, reason="erreur")
    assert AttendanceDay.objects.get(employee=w.alice, date=s.date).status == "rest"


def test_without_the_shifts_module_the_schedule_applies(world, monkeypatch):
    w = world
    plan(w, w.alice, MONDAY)
    monkeypatch.setattr("modules.attendance.services.schedule.is_enabled", lambda *a: False)
    assert planned(w.alice, MONDAY)["shifts"] is None


# ── F25 attendance sheet ─────────────────────────────────────────────────────────────────────
def read(w, user, day=MONDAY, **kw):
    r = api_as(user).get(URL, {"entity": w.hq.pk, "date": day.isoformat(), **kw})
    assert r.status_code == 200, r.content
    return {x["employee_id"]: x for x in r.json()["rows"]}


def save(w, user, *rows, day=MONDAY, note=""):
    return api_as(user).post(f"{URL}?entity={w.hq.pk}", {
        "date": day.isoformat(), "note": note,
        "rows": [{"employee_id": str(e.pk), "in": i, "out": o} for e, i, o in rows]}, format="json")


def test_the_manager_fills_the_sheet_of_a_night(world, django_capture_on_commit_callbacks):
    w = world
    plan(w, w.alice, MONDAY)
    row = read(w, w.fin_line)[str(w.alice.pk)]
    assert row["source"] == "shift" and row["ended"] and not row["in"]
    with django_capture_on_commit_callbacks(execute=True):
        r = save(w, w.fin_line, (w.alice, row["planned_in"], row["planned_out"]), (w.carol, "", ""))
    assert (r.status_code, r.json()) == (200, {"saved": 1}), r.content
    s = Shift.objects.get()
    assert list(Punch.objects.values_list("at", "day")) == [(s.starts_at, MONDAY), (s.ends_at, MONDAY)]
    day = AttendanceDay.objects.get(employee=w.alice, date=MONDAY)
    assert (day.status, day.late_minutes, day.early_minutes, day.overtime_minutes) == ("present", 0, 0, 0)
    assert day.worked_minutes == s.minutes and s.break_minutes              # the break is not overtime
    again = read(w, w.fin_line)[str(w.alice.pk)]
    assert (again["in"], again["out"]) == (row["planned_in"], row["planned_out"])
    assert save(w, w.fin_line, (w.alice, again["in"], again["out"])).json() == {"saved": 0}


def test_a_recorded_time_changes_only_with_a_reason(world):
    w = world
    assert save(w, w.fin_line, (w.carol, "08:00", "17:00")).status_code == 200
    assert save(w, w.fin_line, (w.carol, "08:30", "17:00")).status_code == 422
    assert save(w, w.fin_line, (w.carol, "08:30", "17:00"), note="Erreur de saisie").status_code == 200
    assert Punch.objects.filter(cancelled_at__isnull=False).count() == 1
    assert read(w, w.fin_line)[str(w.carol.pk)]["in"] == "08:30"
    assert Correction.objects.filter(kind="punch_cancelled", reason="Erreur de saisie").exists()
    assert save(w, w.fin_line, (w.carol, "18:00", "17:00"), note="x").status_code == 422


def test_the_break_of_the_schedule_is_not_overtime(world, django_capture_on_commit_callbacks):
    w = world
    for day, out, worked, over in ((0, "17:00", 480, 0), (1, "19:00", 600, 120), (2, "12:00", 240, 0)):
        date = MONDAY + dt.timedelta(days=day)
        with django_capture_on_commit_callbacks(execute=True):
            assert save(w, w.fin_line, (w.carol, "08:00", out), day=date).status_code == 200
        row = AttendanceDay.objects.get(employee=w.carol, date=date)
        if not row.is_holiday:
            assert (row.worked_minutes, row.overtime_minutes) == (worked, over)


def test_sheet_refusals(world):
    w = world
    tomorrow = TODAY + dt.timedelta(days=1)
    assert save(w, w.fin_line, (w.carol, "08:00", ""), day=tomorrow).status_code == 422
    assert save(w, w.fin_line, (w.carol, "midi", "")).status_code == 422
    r = save(w, w.fin_line, (w.alice, "08:00", "17:00"), (w.carol, "17:00", "16:00"))
    assert r.status_code == 422 and w.carol.full_name in str(r.json()["errors"])
    assert not Punch.objects.exists()                                      # all or nothing
    assert save(w, w.fin_line, (w.bob, "08:00", "")).status_code == 403    # another unit
    assert str(w.bob.pk) not in read(w, w.fin_line)
    for user in (w.alice_user, w.outsider):                                # no right, or another entity
        assert api_as(user).get(URL, {"entity": w.hq.pk}).status_code in (403, 404)
        assert save(w, user, (w.alice, "08:00", "")).status_code in (403, 404)
    assert api_as(w.fin_line).get(URL, {"entity": w.hq.pk, "date": "x"}).status_code in (400, 422)


def test_nobody_fills_their_own_line_and_breaks_are_left_alone(world):
    w = world
    w.alice.user = w.fin_line
    w.alice.save(update_fields=["user"])
    assert read(w, w.fin_line)[str(w.alice.pk)]["locked"] == "self"
    assert save(w, w.fin_line, (w.alice, "08:00", "17:00")).status_code == 422
    for hours in ((8, 12), (13, 17)):
        work(w, w.carol, at(MONDAY, hours[0]), at(MONDAY, hours[1]))
    row = read(w, w.fin_line)[str(w.carol.pk)]
    assert row["locked"] == "several" and len(row["punches"]) == 4
    assert save(w, w.fin_line, (w.carol, "09:00", "17:00"), note="x").status_code == 422
    assert A.MANAGE_PUNCHES in A.DEFAULT_POSITIONS["line_manager"]
