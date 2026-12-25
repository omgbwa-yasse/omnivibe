import datetime as dt
from decimal import Decimal

import pytest

from modules.travel_agency import services as s
from modules.travel_agency.models import TravelBooking, TravelPackage
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_file_margin_confirm_cancel():
    w = shop_world()
    pkg = TravelPackage.objects.create(entity=w.entity, name="Dubaï", destination="Dubaï", nights=5,
                                       price_per_person=900000, components=[
                                           {"kind": "hotel", "label": "Hôtel 5 nuits", "cost": 300000,
                                            "price": 360000}])
    cust, partner = w.contact("Client"), w.contact("Conjoint")
    f = s.open_file(customer=cust, destination="Dubaï", departure_date=dt.date(2026, 8, 1),
                    travellers=[cust, partner], package=pkg)
    airline = w.contact("Air X", "company")
    TravelBooking.objects.create(entity=w.entity, file=f, kind="flight", label="DLA-DXB", supplier=airline,
                                 cost=1000000, price=1020000)
    with pytest.raises(RuleError):           # RG04 PNR
        s.confirm(f)
    TravelBooking.objects.filter(kind="flight").update(reference="ABC123")
    with pytest.raises(RuleError):           # RG02 margin 2 % < 5 %
        s.confirm(f)
    s.confirm(f, force=True)
    assert f.invoice.total == Decimal("1740000.00") and s.totals(f)["margin"] == Decimal("140000")
    s.cancel(f, reason="visa refusé")
    assert f.state == "cancelled"
