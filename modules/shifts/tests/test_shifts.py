"""Module 78 — rosters, rules, generation, publication, swaps, reports, interop, rights."""
import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.shifts import defaults
from modules.shifts.models import Requirement, Roster, RotationCycle, Shift, ShiftChange, ShiftType, WorkPost
from modules.shifts.services import reports, roster, swap
from modules.shifts.services.rules import check, night_minutes
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.testing import UserFactory

from .conftest import api_as

TODAY = timezone.localdate()
NEXT_MONDAY = TODAY + dt.timedelta(days=7 - TODAY.weekday())


def st(w, code):
    return ShiftType.objects.get(entity=w.hq, code=code)


def new_roster(w, days=14):
    return roster.create_roster(actor=w.planner, entity_id=w.hq.pk, unit_id=w.finance.pk, starts_on=NEXT_MONDAY,
                                ends_on=NEXT_MONDAY + dt.timedelta(days=days - 1))


def test_t11_defaults_idempotent(world):
    assert ShiftType.objects.filter(entity=world.hq, code="N").exists()
    assert RotationCycle.objects.get(entity=world.hq, code="3X8").days.count() == 10
    assert defaults.install(world.hq.pk) == {}


def test_f05_rg15_and_overlapping_rosters(world):
    new_roster(world)
    with pytest.raises(ValidationError):
        new_roster(world)
    with pytest.raises(ValidationError):
        roster.create_roster(actor=world.hrm, entity_id=world.hq.pk, unit_id=world.tech.pk,
                             starts_on=NEXT_MONDAY, ends_on=NEXT_MONDAY + dt.timedelta(days=400))


def test_f06_rg01_overlap_and_rg03_scope(world):
    r = new_roster(world)
    roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY, shift_type=st(world, "J"))
    with pytest.raises(ValidationError, match="RG01"):
        roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY,
                         shift_type=st(world, "AM"))
    with pytest.raises(ValidationError):                       # bob works in the other unit
        roster.add_shift(actor=world.planner, roster=r, employee=world.bob, date=NEXT_MONDAY,
                         shift_type=st(world, "J"))


def test_f09_rg05_daily_rest_and_rg02_night(world):
    r = new_roster(world)
    roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY, shift_type=st(world, "N"))
    s = Shift.objects.get(employee=world.alice, date=NEXT_MONDAY)
    assert s.ends_at.date() == NEXT_MONDAY + dt.timedelta(days=1) and s.minutes == 450
    assert night_minutes(s.starts_at, s.ends_at, world.hq.pk) == 480
    with pytest.raises(ValidationError, match="RG05"):          # 06:00 → 08:00: 2 h of rest only
        roster.add_shift(actor=world.planner, roster=r, employee=world.alice,
                         date=NEXT_MONDAY + dt.timedelta(days=1), shift_type=st(world, "J"))


def test_f09_rg08_weekly_max_and_p10_warning(world):
    from omni.core.settings import set_setting
    r = new_roster(world)
    long = ShiftType.objects.create(entity=world.hq, code="L", name="Long", starts_at=dt.time(7), ends_at=dt.time(17),
                                    break_minutes=0)
    for i in range(4):
        roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY + dt.timedelta(days=i),
                         shift_type=long)
    extra = roster.build_shift(roster=r, employee=world.alice, date=NEXT_MONDAY + dt.timedelta(days=4),
                               shift_type=long)
    blocking, _w = check(extra)
    assert any(b["code"] == "RG08" for b in blocking)            # 50 h > 48 h
    set_setting("shifts", "rules.blocking", False, actor=world.hrm, target_id=world.hq.pk)
    blocking, warnings = check(extra)
    assert not blocking and any(w["code"] == "RG08" for w in warnings)


def test_f07_generate_from_cycle(world):
    r = new_roster(world, days=8)
    cycle = RotationCycle.objects.get(entity=world.hq, code="2X12")
    cycle.starts_on = NEXT_MONDAY
    cycle.save()
    out = roster.generate(actor=world.planner, roster=r, team=world.team, cycle=cycle)
    assert out["created"] == 8 and not out["refused"]           # 2 members × 4 worked days
    again = roster.generate(actor=world.planner, roster=r, team=world.team, cycle=cycle)
    assert again["created"] == 0 and again["skipped"] == 8


def test_f08_copy_week(world):
    r = new_roster(world)
    roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY, shift_type=st(world, "J"))
    out = roster.copy_week(actor=world.planner, roster=r, source_monday=NEXT_MONDAY,
                           target_monday=NEXT_MONDAY + dt.timedelta(days=7))
    assert out["created"] == 1
    assert Shift.objects.filter(employee=world.alice, date=NEXT_MONDAY + dt.timedelta(days=7)).exists()


def test_f10_publish_change_lock_reopen(world, django_capture_on_commit_callbacks):
    r = new_roster(world)
    s, _w = roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY,
                             shift_type=st(world, "J"))
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        roster.publish(actor=world.planner, roster=r)
    assert callbacks
    with pytest.raises(ValidationError):                         # a published shift changes with a reason
        roster.update_shift(actor=world.planner, shift=s, shift_type=st(world, "M"))
    roster.update_shift(actor=world.planner, shift=s, shift_type=st(world, "M"), reason="besoin")
    assert ShiftChange.objects.filter(shift=s, kind="changed").exists()
    with pytest.raises(PermissionDenied):
        roster.lock(actor=world.planner, roster=r)
    roster.lock(actor=world.hrm, roster=r)
    with pytest.raises(InvalidTransition):                       # RG14
        roster.update_shift(actor=world.hrm, shift=s, shift_type=st(world, "J"), reason="x")
    roster.reopen(actor=world.hrm, roster=r, reason="erreur")
    assert Roster.objects.get(pk=r.pk).status == "published"


def test_f10_publish_refused_on_blocking_issue(world):
    from omni.core.settings import set_setting
    r = new_roster(world)
    long = ShiftType.objects.create(entity=world.hq, code="L", name="Long", starts_at=dt.time(6), ends_at=dt.time(20))
    set_setting("shifts", "rules.blocking", False, actor=world.hrm, target_id=world.hq.pk)
    roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY, shift_type=long)
    set_setting("shifts", "rules.blocking", True, actor=world.hrm, target_id=world.hq.pk)
    with pytest.raises(ValidationError):                          # 14 h > 10 h now blocking
        roster.publish(actor=world.planner, roster=r)


def test_f11_swap_flow_and_sod(world):
    r = new_roster(world)
    a, _w = roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY,
                             shift_type=st(world, "J"))
    roster.publish(actor=world.planner, roster=r)
    with pytest.raises(PermissionDenied):                         # carol has no account: bob is not in scope
        swap.request_swap(actor=world.bob_user, shift=a, colleague=world.carol)
    req = swap.request_swap(actor=world.alice_user, shift=a, colleague=world.carol)
    with pytest.raises(PermissionDenied):
        swap.answer(actor=world.alice_user, req=req, accept=True)
    carol_user = UserFactory()                                     # give carol an account for the test
    req.colleague.user = carol_user
    req.colleague.save(update_fields=["user"])
    swap.answer(actor=carol_user, req=req, accept=True)
    with pytest.raises(ValidationError):                           # SoD1
        swap.decide(actor=world.alice_user, req=req, approve=True)
    swap.decide(actor=world.planner, req=req, approve=True)
    assert Shift.objects.get(pk=a.pk).employee_id == world.carol.pk


def test_f13_reports(world):
    r = new_roster(world)
    post = WorkPost.objects.create(entity=world.hq, code="ACC", name="Accueil", unit=world.finance)
    Requirement.objects.create(entity=world.hq, post=post, shift_type=st(world, "J"), weekday=0, headcount=2)
    roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY,
                     shift_type=st(world, "J"), post=post)
    cov = reports.coverage(world.hq.pk, NEXT_MONDAY, NEXT_MONDAY, world.finance.pk)
    assert cov == [{"date": str(NEXT_MONDAY), "post": "Accueil", "shift_type": "J", "needed": 2, "planned": 1,
                    "rate": 50}]
    h = reports.hours(world.hq.pk, NEXT_MONDAY, NEXT_MONDAY + dt.timedelta(days=6))
    assert h[0]["work_minutes"] == 480


def test_f16_exit_cancels_future_shifts(world):
    from modules.shifts.services.handlers import on_exit
    r = new_roster(world)
    roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY, shift_type=st(world, "J"))
    on_exit("hr.exit_confirmed", {"employee_id": str(world.alice.pk), "effective_on": str(TODAY)})
    assert not Shift.objects.filter(employee=world.alice).exists()   # draft shifts are deleted


def test_api_grid_rights_and_ics(world):
    r = new_roster(world)
    client = api_as(world.planner)
    res = client.post(f"/api/v1/shifts/rosters/{r.pk}/shifts", {"employee_id": str(world.alice.pk),
                                                                "date": str(NEXT_MONDAY),
                                                                "shift_type_id": str(st(world, "J").pk)},
                      format="json")
    assert res.status_code == 201, res.json()
    grid = client.get(f"/api/v1/shifts/rosters/{r.pk}/grid", {"check": "true"}).json()
    assert len(grid["shifts"]) == 1 and grid["can_plan"] and not grid["can_lock"]
    assert api_as(world.outsider).get(f"/api/v1/shifts/rosters/{r.pk}/grid").status_code == 404
    assert api_as(world.alice_user).post(f"/api/v1/shifts/rosters/{r.pk}/publish").status_code in (403, 404)
    assert client.post(f"/api/v1/shifts/rosters/{r.pk}/publish").status_code == 200
    me = api_as(world.alice_user).get("/api/v1/shifts/me", {"entity": world.hq.pk}).json()
    assert len(me["shifts"]) == 1
    ics = api_as(world.alice_user).get("/api/v1/shifts/me/ics", {"entity": world.hq.pk})
    assert ics.content.decode().startswith("BEGIN:VCALENDAR") and "UID:shift-" in ics.content.decode()


def test_f15_import_simulation(world):
    r = new_roster(world)
    n, d = world.alice.number, NEXT_MONDAY
    csv = f"matricule;date;quart\n{n};{d};J\n{n};{d};AM\nX;{d};J\n"

    def send(dry):
        f = SimpleUploadedFile("q.csv", csv.encode(), content_type="text/csv")
        return api_as(world.planner).post(f"/api/v1/shifts/rosters/{r.pk}/import",
                                          {"file": f, "dry_run": dry}, format="multipart")

    out = send("true").json()
    assert out["created"] == 1 and len(out["errors"]) == 2       # overlap + unknown number
    assert not Shift.objects.filter(roster=r).exists()
    send("false")
    assert Shift.objects.filter(roster=r).count() == 1


def test_t6_used_shift_type_locked(world):
    r = new_roster(world)
    roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY, shift_type=st(world, "J"))
    client = api_as(world.hrm)
    res = client.patch(f"/api/v1/shifts/shift-types/{st(world, 'J').pk}", {"starts_at": "09:00"}, format="json")
    assert res.status_code == 422
    assert client.delete(f"/api/v1/shifts/shift-types/{st(world, 'J').pk}").status_code == 422
