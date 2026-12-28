"""treasury_forecast: opening, items, scenario, shortfall."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from addons.treasury_forecast import services as s
from addons.treasury_forecast.models import Forecast
from modules.treasury.models import CashAccount, ForecastItem
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_weeks_and_shortfall(django_capture_on_commit_callbacks):
    w = shop_world()
    today = timezone.localdate()
    monday = today - dt.timedelta(days=today.weekday())
    CashAccount.objects.create(entity=w.entity, code="bq", name="Banque", kind="bank", currency="XAF",
                               opening_balance=1000, opening_date=monday - dt.timedelta(days=30))
    ForecastItem.objects.create(entity=w.entity, date=monday + dt.timedelta(days=8), amount=-5000, label="Loyer")
    ForecastItem.objects.create(entity=w.entity, date=monday + dt.timedelta(days=20), amount=6000, label="Client")
    with django_capture_on_commit_callbacks(execute=True):
        f = s.compute(Forecast.objects.create(entity=w.entity, name="Base", start=today))
    assert f.opening == Decimal(1000) and len(f.rows) == 13
    assert f.rows[1]["closing"] == "-4000.00" and f.lowest == Decimal("-4000.00")
    assert f.rows[-1]["closing"] == "2000.00"
