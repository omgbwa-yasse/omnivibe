"""fixed_assets_inventory_scan: readings feed the module's own inventory counts."""
import datetime as dt

import pytest

from addons.fixed_assets_inventory_scan import services as s
from modules.fixed_assets import services as fa
from modules.fixed_assets.models import Count
from modules.fixed_assets.tests.conftest import f  # noqa: F401
from modules.fixed_assets.tests.test_fixed_assets import make
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_scan_feeds_the_counts(f):  # noqa: F811
    a1 = make(f, name="Photocopieur", location="Bureau 1", serial_number="SN-77")
    a2 = make(f, name="Serveur", location="Bureau 1")
    other = make(f, name="Groupe électrogène", location="Cour")
    inv = fa.open_inventory(actor=f.boss, entity_id=f.entity.id, name="Inventaire", date=dt.date(2026, 6, 30),
                            location="Bureau 1")
    assert s.read(actor=f.boss, inventory=inv, code="sn-77", location="Bureau 2").result == "counted"
    s.read(actor=f.boss, inventory=inv, code=a2.number.lower(), condition="damaged")
    assert s.read(actor=f.boss, inventory=inv, code="XYZ").result == "unknown"
    assert s.read(actor=f.boss, inventory=inv, code=other.number).result == "not_expected"
    c1, c2 = Count.objects.get(inventory=inv, asset=a1), Count.objects.get(inventory=inv, asset=a2)
    assert (c1.status, c1.location_seen, c2.status) == ("found", "Bureau 2", "damaged")
    assert s.anomalies(inv)["unknown"] == ["XYZ"]
    fa.close_inventory(actor=f.boss, inventory=inv)
    inv.refresh_from_db()
    with pytest.raises(RuleError):
        s.read(actor=f.boss, inventory=inv, code="sn-77")
