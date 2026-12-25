"""Add-ons of module 36: fleet_gps (positions, retention) and fleet_billing (delivery fees invoiced)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.contacts.models import Contact
from modules.fleet import permissions as P
from modules.fleet.models import Delivery, VehiclePosition, Zone
from modules.fleet.services import addons
from modules.fleet.services import deliveries as dlv
from modules.fleet.services import rounds as rnd
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, holder

from .conftest import api_as

TODAY = timezone.localdate()


def test_positions_rights_validation_last_and_purge(co):
    van, alice = co.vehicle(), co.driver(co.alice)
    with pytest.raises(PermissionDenied):                       # no round today with this vehicle
        addons.report_positions(actor=co.alice, vehicle=van, points=[{"latitude": 4.05, "longitude": 9.7}])
    rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk, driver_id=alice.pk,
                     delivery_ids=[co.delivery().pk])
    with pytest.raises(ValidationError):
        addons.report_positions(actor=co.alice, vehicle=van, points=[{"latitude": 95, "longitude": 9.7}])
    with pytest.raises(ValidationError):
        addons.report_positions(actor=co.alice, vehicle=van, points=[
            {"latitude": 4, "longitude": 9, "at": (timezone.now() + dt.timedelta(hours=1)).isoformat()}])
    old = (timezone.now() - dt.timedelta(days=120)).isoformat()
    assert addons.report_positions(actor=co.manager, vehicle=van, source="device", points=[
        {"latitude": 4.0, "longitude": 9.6, "at": old},
        {"latitude": "4.0511", "longitude": "9.7679", "speed_kmh": 32}]) == 2
    last = api_as(co.dispatcher).get(f"/api/v1/fleet/positions?entity={co.ent.id}").json()["data"]
    assert last[0]["plate"] == van.plate and Decimal(str(last[0]["latitude"])) == Decimal("4.0511")
    assert api_as(co.alice).get(f"/api/v1/fleet/positions?entity={co.ent.id}").status_code == 403
    assert addons.purge_positions() == 1 and VehiclePosition.objects.count() == 1


def _delivered(co, contact, zone, weight=50, user=None):
    user = user or co.alice
    van, alice = co.vehicle(plate=f"LT {Delivery.objects.count()} XY"), co.driver(user)
    d = co.delivery(contact_id=contact.pk, zone_id=zone.pk, weight=weight)
    r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk,
                         driver_id=alice.pk, delivery_ids=[d.pk])
    rnd.start_round(actor=user, round_=r, start_km=10000)
    return dlv.deliver(actor=user, delivery=Delivery.objects.get(pk=d.pk), received_by="Mme Ekané")


def test_billing_grouped_and_each(co, django_capture_on_commit_callbacks):
    shop = Contact.objects.create(entity=co.ent, kind="company", name="Boutique Ndoumbè")
    zone = Zone.objects.create(entity=co.ent, code="akwa", labels={"fr": "Akwa"}, fee=Decimal("2000"),
                               fee_per_kg=Decimal("10"))
    d = _delivered(co, shop, zone)
    assert addons.fee_of(d) == Decimal("2500.00")
    with pytest.raises(ValidationError):                        # P12 off by default
        addons.bill_deliveries(actor=co.dispatcher, entity_id=co.ent.id)
    admin = holder(PositionFactory(unit=co.unit, title="Administrateur flotte"), P.ADMIN)
    set_setting("fleet", "billing.mode", "grouped", actor=admin, target_id=co.ent.id)
    with pytest.raises(PermissionDenied):
        addons.bill_deliveries(actor=co.alice, entity_id=co.ent.id)
    pending = api_as(co.dispatcher).get(f"/api/v1/fleet/billing?entity={co.ent.id}").json()
    assert pending["mode"] == "grouped" and len(pending["data"]) == 1
    numbers = addons.bill_deliveries(actor=co.dispatcher, entity_id=co.ent.id)
    d.refresh_from_db()
    assert len(numbers) == 1 and d.invoice_ref == numbers[0] and d.fee == Decimal("2500.00")
    assert addons.bill_deliveries(actor=co.dispatcher, entity_id=co.ent.id) == []      # never twice

    set_setting("fleet", "billing.mode", "each", actor=admin, target_id=co.ent.id)
    with django_capture_on_commit_callbacks(execute=True):
        d2 = _delivered(co, shop, zone, weight=0, user=co.bruno)
    d2.refresh_from_db()
    assert d2.invoice_ref and d2.fee == Decimal("2000.00")
