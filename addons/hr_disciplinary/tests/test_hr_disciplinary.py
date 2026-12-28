"""hr_disciplinary: RG01–RG05 and the API contract."""
import datetime as dt

import pytest
from django.utils import timezone

from addons.hr_disciplinary import services as s
from addons.hr_disciplinary.models import Case
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def _case(company, known=0, **kw):  # noqa: F811
    today = timezone.localdate()
    return Case.objects.create(entity=company.hq, employee=company.alice, facts="Absence injustifiée de 3 jours",
                               fact_date=today - dt.timedelta(days=known + 1),
                               known_on=today - dt.timedelta(days=known), **kw)


def test_procedure_rules(company):  # noqa: F811
    old = _case(company, known=90)
    with pytest.raises(RuleError, match="RG01"):
        s.convene(old, hearing_at=(timezone.now() + dt.timedelta(days=5)).isoformat())

    c = _case(company)
    with pytest.raises(RuleError, match="RG02"):
        s.convene(c, hearing_at=timezone.now().isoformat())
    with pytest.raises(RuleError, match="RG03"):
        s.decide(c, sanction="warning", reasons="x")
    s.convene(c, hearing_at=(timezone.now() + dt.timedelta(days=3)).isoformat())
    assert c.state == "convened" and c.number.startswith("DISC-")
    with pytest.raises(RuleError, match="RG03"):  # before the hearing
        s.decide(c, sanction="warning", reasons="x")

    Case.objects.filter(pk=c.pk).update(hearing_at=timezone.now() - dt.timedelta(hours=1))
    c.refresh_from_db()
    with pytest.raises(RuleError, match="RG04"):
        s.decide(c, sanction="suspension", suspension_days=12, reasons="Récidive")
    with pytest.raises(RuleError, match="RG04"):
        s.decide(c, sanction="blame", reasons="")
    s.decide(c, sanction="suspension", suspension_days=3, reasons="Récidive", statement="Malade")
    assert c.state == "decided" and c.suspension_days == 3
    s.close(c)
    assert s.history(company.alice.pk)[0]["sanction"] == "suspension"

    d = _case(company)
    with pytest.raises(RuleError, match="RG05"):
        s.drop(d)
    s.drop(d, reason="Faits non établis")
    assert d.state == "cancelled"
