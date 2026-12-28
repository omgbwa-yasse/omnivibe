"""fleet_optimizer: shortest order written through rounds.reorder, unplaced at the end."""
from decimal import Decimal

import pytest

from addons.fleet_optimizer import services as s
from addons.fleet_optimizer.models import Depot, Plan, Point
from modules.fleet.models import Delivery
from modules.fleet.services import rounds as rnd
from modules.fleet.tests.conftest import co  # noqa: F401
from modules.fleet.tests.test_services import TODAY

pytestmark = pytest.mark.django_db


def test_optimize(co):  # noqa: F811
    far, near, mid, nowhere = (co.delivery(name=n, weight=10) for n in ("Loin", "Près", "Milieu", "Sans GPS"))
    r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=co.vehicle().pk,
                         driver_id=co.driver(co.alice).pk, delivery_ids=[far.pk, nowhere.pk, near.pk, mid.pk])
    Depot.objects.create(entity=co.ent, name="Dépôt Bonabéri", latitude=4.0, longitude=9.6, is_default=True)
    for d, lat in ((far, "4.30"), (near, "4.01"), (mid, "4.10")):
        Point.objects.create(entity=co.ent, delivery=d, latitude=Decimal(lat), longitude=Decimal("9.6"))
    p = s.optimize(Plan.objects.create(entity=co.ent, round=r), actor=co.dispatcher)
    order = list(Delivery.objects.filter(round=r).order_by("sequence").values_list("recipient_name", flat=True))
    assert order == ["Près", "Milieu", "Loin", "Sans GPS"]
    assert p.km_after < p.km_before and p.unplaced == [nowhere.number]
