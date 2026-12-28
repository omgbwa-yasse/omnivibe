"""shifts_auto: fills the needs, balances, never duplicates, lists the gaps."""
import pytest

from addons.shifts_auto import services as s
from addons.shifts_auto.models import Run
from modules.attendance.tests.conftest import company  # noqa: F401
from modules.shifts.models import Requirement, Shift, WorkPost
from modules.shifts.tests.conftest import world  # noqa: F401
from modules.shifts.tests.test_shifts import NEXT_MONDAY, new_roster, st
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_fill_balances_and_lists_gaps(world):  # noqa: F811
    post = WorkPost.objects.create(entity=world.hq, code="ACC", name="Accueil", unit=world.finance)
    Requirement.objects.create(entity=world.hq, post=post, shift_type=st(world, "J"), weekday=0, headcount=2)
    Requirement.objects.create(entity=world.hq, post=post, shift_type=st(world, "J"), weekday=1, headcount=9)
    r = new_roster(world, days=7)
    run = s.fill(Run.objects.create(entity=world.hq, roster=r), actor=world.planner)
    monday = Shift.objects.filter(roster=r, date=NEXT_MONDAY)
    assert monday.count() == 2 and len({x.employee_id for x in monday}) == 2
    assert run.state == "done" and run.unfilled > 0 and run.details[0]["missing"] > 0
    before = Shift.objects.filter(roster=r).count()
    s.fill(run, actor=world.planner)                        # RG01: already planned shifts count
    assert Shift.objects.filter(roster=r).count() == before


def test_needs_required(world):  # noqa: F811
    r = new_roster(world, days=7)
    with pytest.raises(RuleError):
        s.fill(Run.objects.create(entity=world.hq, roster=r), actor=world.planner)
