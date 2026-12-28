"""maintenance_contractors: validity, quote, order through the module, overrun, rating."""
import datetime as dt

import pytest
from django.utils import timezone

from addons.maintenance_contractors import services as s
from addons.maintenance_contractors.models import Assignment, Contractor
from modules.maintenance.tests.conftest import plant  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_contractor_flow(plant):  # noqa: F811
    today = timezone.localdate()
    c = Contractor.objects.create(entity=plant.ent, name="Froid Service", trades="froid",
                                  accreditation_until=today - dt.timedelta(days=1))
    wo = plant.wo()
    a = Assignment.objects.create(entity=plant.ent, work_order=wo, contractor=c)
    with pytest.raises(RuleError):
        s.quote(a, amount=100000)
    c.accreditation_until = today + dt.timedelta(days=30)
    c.save()
    s.quote(a, amount=100000)
    s.order(a, actor=plant.manager)
    wo.refresh_from_db()
    assert wo.contractor == "Froid Service"
    s.arrived(a)
    with pytest.raises(RuleError):
        s.done(a, actor=plant.manager, invoiced=150000)
    s.done(a, actor=plant.manager, invoiced=105000, score=4)
    wo.refresh_from_db()
    c.refresh_from_db()
    assert wo.external_cost == 105000 and c.rating == 4 and not a.late
