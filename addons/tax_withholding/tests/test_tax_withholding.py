"""tax_withholding: amount, threshold, certificate, monthly return frozen."""
import datetime as dt

import pytest

from addons.tax_withholding import services as s
from addons.tax_withholding.models import Declaration, Rate, Withholding
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_withholding_and_return():
    w = shop_world()
    r = Rate.objects.create(entity=w.entity, code="IRNC", name="IR sur honoraires", percent="5.5", threshold=50000)
    d = dt.date(2026, 3, 5)
    small = Withholding.objects.create(entity=w.entity, rate=r, supplier="Cabinet A", reference="F1", date=d,
                                       base=10000)
    with pytest.raises(RuleError):
        s.withhold(small)
    x = Withholding.objects.create(entity=w.entity, rate=r, supplier="Cabinet B", reference="F2", date=d,
                                   base=1000000)
    s.withhold(x)
    assert x.amount == 55000 and x.number.startswith("RAS-")
    dec = Declaration.objects.create(entity=w.entity, year=2026, month=3)
    s.file(dec, reference="DGI-123")
    x.refresh_from_db()
    assert dec.total == 55000 and dec.count == 1 and x.state == "declared"
    with pytest.raises(RuleError):
        s.cancel(x)
