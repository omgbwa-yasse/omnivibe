import datetime as dt
from decimal import Decimal

import pytest

from addons.quality_suppliers import services as s
from addons.quality_suppliers.models import Audit, Evaluation, Incident, Supplier
from modules.quality.tests.conftest import co  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db
D = dt.date


def test_scoring_and_status(co):  # noqa: F811
    sup = Supplier.objects.create(entity=co.ent, name="Capsules SA", critical=True)
    with pytest.raises(RuleError, match="audit"):
        s.approve(sup)
    Audit.objects.create(entity=co.ent, supplier=sup, date=D(2026, 1, 10), auditor="QA", result="ok")
    s.approve(sup)
    with pytest.raises(RuleError):
        Incident.objects.create(entity=co.ent, supplier=sup, nonconformity=co.nc())          # internal source
    for sev in ("major", "critical"):
        Incident.objects.create(entity=co.ent, supplier=sup,
                                nonconformity=co.nc(source="supplier", severity=sev, detected_on=D(2026, 3, 1)))
    e = Evaluation.objects.create(entity=co.ent, supplier=sup, period_start=D(2026, 1, 1), period_end=D(2026, 6, 30),
                                  delivery=Decimal(5), price=Decimal(6), service=Decimal(5))
    assert e.nc_count == 2 and e.quality == 2 and e.grade == "C"
    sup.refresh_from_db()
    assert sup.state == "conditional"
    Evaluation.objects.create(entity=co.ent, supplier=sup, period_start=D(2026, 7, 1), period_end=D(2026, 12, 31),
                              delivery=Decimal(0), price=Decimal(0), service=Decimal(0))
    sup.refresh_from_db()
    assert sup.state == "blocked"
