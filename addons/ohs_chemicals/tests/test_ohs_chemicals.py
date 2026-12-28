"""ohs_chemicals: pictograms, SDS age, CMR exposure kept, withdrawal closes exposures."""
import datetime as dt

import pytest
from django.db import transaction
from django.utils import timezone

from addons.ohs_chemicals import services as s
from addons.ohs_chemicals.models import Chemical, Exposure
from modules.attendance.tests.conftest import company  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_register(company):  # noqa: F811
    today = timezone.localdate()
    with pytest.raises(RuleError):
        Chemical.objects.create(entity=company.hq, name="Acétone", pictograms="GHS02, GHS11")
    c = Chemical.objects.create(entity=company.hq, name="Benzène", pictograms="ghs02, GHS08", cmr=True,
                                sds_date=today - dt.timedelta(days=4 * 366))
    assert c.pictograms == "GHS02,GHS08" and s.sds_status(c) == "to_review"
    s.review_sds(c, sds_date=today.isoformat())
    assert s.sds_status(c) == "ok"
    with pytest.raises(RuleError):
        Exposure.objects.create(entity=company.hq, chemical=c, employee=company.alice, started_on=today)
    e = Exposure.objects.create(entity=company.hq, chemical=c, employee=company.alice, started_on=today,
                                protection="Masque ABEK")
    with pytest.raises(RuleError), transaction.atomic():
        e.delete()
    s.withdraw(c)
    e.refresh_from_db()
    assert e.ended_on == today
