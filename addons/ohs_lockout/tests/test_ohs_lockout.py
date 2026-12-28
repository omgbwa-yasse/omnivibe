"""ohs_lockout: four eyes, padlocks, release only when all are removed."""
import pytest

from addons.ohs_lockout import services as s
from addons.ohs_lockout.models import Lock, Lockout
from modules.attendance.tests.conftest import company  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_lockout_flow(company):  # noqa: F811
    lo = Lockout.objects.create(entity=company.hq, equipment="Presse P3", energies="électrique", reason="Courroie")
    with pytest.raises(RuleError):
        Lock.objects.create(entity=company.hq, lockout=lo, holder=company.alice, tag="C1")
    s.isolate(lo, actor=company.alice_user)
    with pytest.raises(RuleError):
        s.verify(lo, actor=company.alice_user)
    s.verify(lo, actor=company.bob_user)
    lock = Lock.objects.create(entity=company.hq, lockout=lo, holder=company.alice, tag="C1")
    with pytest.raises(RuleError):
        Lock.objects.create(entity=company.hq, lockout=lo, holder=company.alice, tag="C2")
    with pytest.raises(RuleError):
        s.release(lo)
    with pytest.raises(RuleError):
        s.remove(lock, actor=company.bob_user)
    s.remove(lock, actor=company.alice_user)
    s.release(lo)
    assert lo.state == "released" and lo.number.startswith("CONS-")
