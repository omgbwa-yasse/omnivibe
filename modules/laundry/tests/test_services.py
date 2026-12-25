from decimal import Decimal

import pytest

from modules.laundry import services as s
from modules.laundry.models import Claim, LaundryService
from omni.core.errors import InvalidTransition
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_deposit_workflow_and_claim():
    w = shop_world()
    shirt = LaundryService.objects.create(entity=w.entity, item_type="Chemise", price=1000, express_price=1500,
                                          turnaround_hours=48)
    suit = LaundryService.objects.create(entity=w.entity, item_type="Costume", treatment="dry_clean", price=5000,
                                         express_price=7000, turnaround_hours=72)
    dep = s.receive(customer=w.contact(), items=[{"service": shirt}, {"service": suit}], express=True, advance=2000)
    assert dep.total == Decimal("8500.00") and dep.items.first().tag == f"{dep.number}-1"
    with pytest.raises(InvalidTransition):
        s.pickup(dep)
    for item in dep.items.all():
        for _ in range(3):
            s.advance_item(item)
    dep.refresh_from_db()
    assert dep.state == "ready" and s.find_by_tag(w.entity, f"{dep.number}-2").service == suit
    s.pickup(dep, amount=6500)
    assert dep.invoice.state == "paid"
    claim = Claim.objects.create(entity=w.entity, item=dep.items.first(), description="Tache")
    s.settle_claim(claim, accept=True, compensation=1500)
    assert claim.state == "accepted"
