"""ohs_medical: outcome required, restrictions, next visit planned."""
import datetime as dt

import pytest
from django.utils import timezone

from addons.ohs_medical import services as s
from addons.ohs_medical.models import Visit
from modules.attendance.tests.conftest import company  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_record_and_next(company):  # noqa: F811
    today = timezone.localdate()
    v = Visit.objects.create(entity=company.hq, employee=company.alice, kind="hiring", due_on=today)
    with pytest.raises(RuleError):
        s.record(v, outcome="")
    with pytest.raises(RuleError):
        s.record(v, outcome="restricted")
    with pytest.raises(RuleError):
        s.record(v, outcome="fit", done_on=today + dt.timedelta(days=2))
    s.record(v, outcome="restricted", restrictions="Pas de port de charges > 10 kg")
    nxt = Visit.objects.exclude(pk=v.pk).get(employee=company.alice)
    assert v.number.startswith("VM-") and nxt.kind == "periodic" and nxt.due_on == s.add_months(today, 24)
    s.record(nxt, outcome="unfit")
    assert Visit.objects.filter(employee=company.alice, kind="return", state="planned").exists()
    old = Visit.objects.create(entity=company.hq, employee=company.bob, due_on=today - dt.timedelta(days=1))
    assert list(s.overdue(company.hq.pk)) == [old]
