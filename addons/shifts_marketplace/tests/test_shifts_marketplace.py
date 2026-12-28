"""shifts_marketplace: offer, claim, approve; own shift refused; refusal needs a note."""
import pytest

from addons.shifts_marketplace import services as s
from modules.attendance.tests.conftest import company  # noqa: F401
from modules.shifts.services import roster
from modules.shifts.tests.conftest import world  # noqa: F401
from modules.shifts.tests.test_shifts import NEXT_MONDAY, new_roster, st
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_offer_claim_approve(world, django_capture_on_commit_callbacks):  # noqa: F811
    r = new_roster(world)
    shift, _w = roster.add_shift(actor=world.planner, roster=r, employee=world.alice, date=NEXT_MONDAY,
                                 shift_type=st(world, "J"))
    with pytest.raises(RuleError):                          # RG01: roster not published
        s.offer(actor=world.alice_user, shift=shift)
    roster.publish(actor=world.planner, roster=r)
    shift.refresh_from_db()
    o = s.offer(actor=world.alice_user, shift=shift)
    with pytest.raises(RuleError):
        s.offer(actor=world.alice_user, shift=shift)
    with pytest.raises(RuleError):                          # own shift
        s.claim(o, employee_id=world.alice.pk)
    s.claim(o, employee_id=world.carol.pk)
    with pytest.raises(RuleError):
        s.refuse(o)
    s.approve(o, actor=world.planner)
    shift.refresh_from_db()
    assert o.state == "approved" and shift.employee_id == world.carol.pk
