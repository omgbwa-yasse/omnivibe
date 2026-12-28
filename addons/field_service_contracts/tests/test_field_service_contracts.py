"""field_service_contracts: coverage at request, hours counted at closing, invoiced-although-covered flag."""
import datetime as dt

import pytest
from django.utils import timezone

from addons.field_service_contracts import services as s
from addons.field_service_contracts.models import Contract, Coverage
from modules.field_service.services import interventions as svc
from modules.field_service.tests.conftest import co  # noqa: F401
from modules.field_service.tests.test_services import _finish

pytestmark = pytest.mark.django_db


def test_coverage(co, django_capture_on_commit_callbacks):  # noqa: F811
    today = timezone.localdate()
    with django_capture_on_commit_callbacks(execute=True):
        i0 = co.request()
    assert not Coverage.objects.get(intervention=i0).covered
    c = Contract.objects.create(entity=co.ent, customer=co.customer, starts_on=today, included_hours=10,
                                ends_on=today + dt.timedelta(days=365))
    with django_capture_on_commit_callbacks(execute=True):
        i = co.scheduled()
    cov = Coverage.objects.get(intervention=i)
    assert cov.covered and c.number in cov.reason
    i = _finish(co, i)
    with django_capture_on_commit_callbacks(execute=True):
        svc.validate_intervention(actor=co.dispatcher, intervention=i, billable=True)
    cov.refresh_from_db()
    c.refresh_from_db()
    assert cov.invoiced_although_covered and c.used_hours == cov.hours
