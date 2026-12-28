import datetime as dt

import pytest

from addons.legal_corporate import services as s
from addons.legal_corporate.models import Holder, Meeting, Movement, Office, Resolution
from omni.sector import RuleError
from omni.testing import EntityFactory

pytestmark = pytest.mark.django_db
D = dt.date


def test_register_meeting_and_votes():
    ent = EntityFactory()
    a = Holder.objects.create(entity=ent, name="Holding A")
    b = Holder.objects.create(entity=ent, name="M. B")
    Movement.objects.create(entity=ent, kind="issue", date=D(2026, 1, 2), to_holder=a, shares=700)
    Movement.objects.create(entity=ent, kind="issue", date=D(2026, 1, 2), to_holder=b, shares=300)
    mv = Movement.objects.create(entity=ent, kind="transfer", date=D(2026, 2, 1), from_holder=a, to_holder=b,
                                 shares=100)
    assert mv.number.startswith("MVT-")
    a.refresh_from_db(); b.refresh_from_db()
    assert (a.shares, b.shares) == (600, 400) and s.total_shares(ent.id) == 1000
    with pytest.raises(RuleError):
        Movement.objects.create(entity=ent, kind="cancel", date=D(2026, 3, 1), from_holder=b, shares=500)
    with pytest.raises(RuleError, match="15"):
        Meeting.objects.create(entity=ent, body="ago", date=D(2026, 6, 10), convened_on=D(2026, 6, 1), agenda="x")
    m = Meeting.objects.create(entity=ent, body="age", date=D(2026, 6, 30), convened_on=D(2026, 6, 1),
                               agenda="Augmentation de capital")
    s.hold(m, present_shares=600)
    assert m.quorum_reached
    r1 = Resolution.objects.create(entity=ent, meeting=m, text="Augmentation", votes_for=400, votes_against=200)
    r2 = Resolution.objects.create(entity=ent, meeting=m, text="Pouvoirs", votes_for=390, votes_against=210)
    assert r1.adopted and not r2.adopted          # ⅔ for an extraordinary meeting
    s.sign_minutes(m, minutes="PV signé")
    with pytest.raises(RuleError):
        Resolution.objects.create(entity=ent, meeting=m, text="Trop tard", votes_for=1)


def test_board_quorum_from_offices():
    ent = EntityFactory()
    for i in range(4):
        Office.objects.create(entity=ent, person=f"Admin {i}", role="Administrateur", starts_on=D(2025, 1, 1))
    m = Meeting.objects.create(entity=ent, body="board", date=D(2026, 3, 10), convened_on=D(2026, 3, 1), agenda="x")
    s.hold(m, present_members=1)
    assert not m.quorum_reached
    r = Resolution.objects.create(entity=ent, meeting=m, text="Budget", votes_for=1)
    assert not r.adopted
