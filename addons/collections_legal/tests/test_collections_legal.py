"""collections_legal: forward only, notice delay, fees and recoveries capped, outcome."""
import datetime as dt

import pytest
from django.utils import timezone

from addons.collections_legal import services as s
from addons.collections_legal.models import LegalCase
from modules.collections import services as col
from modules.collections.models import Case
from modules.collections.tests.conftest import c  # noqa: F401
from modules.collections.tests.test_collections import TODAY, books
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_legal(c, django_capture_on_commit_callbacks):  # noqa: F811
    books(c)
    col.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    case = Case.objects.get(entity=c.entity, partner_ref="C1")
    with pytest.raises(RuleError):                          # RG01: not handed over yet
        LegalCase.objects.create(entity=c.entity, case=case, claimed=case.balance)
    with django_capture_on_commit_callbacks(execute=True):
        col.escalate(actor=c.boss, case=case, reason="Aucune réponse aux relances")
    lc = LegalCase.objects.get(case=case)
    assert lc.claimed == case.overdue
    with pytest.raises(RuleError):
        s.advance(lc, stage="injunction")                   # RG02: delay of the notice
    lc.notice_on = timezone.localdate() - dt.timedelta(days=10)
    s.advance(lc, stage="injunction")
    with pytest.raises(RuleError):
        s.advance(lc, stage="notice")
    s.record(lc, fee=50000)
    with pytest.raises(RuleError):
        s.record(lc, recovered=lc.claimed + 60000)
    s.record(lc, recovered=lc.claimed)
    with pytest.raises(RuleError):
        s.advance(lc, stage="closed")
    s.advance(lc, stage="closed", outcome="Payé après injonction")
    assert lc.number.startswith("CTX-") and lc.events.count() == 4
