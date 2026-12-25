"""Services of module 36: fleet, compliance, fuel, rounds, proof of delivery, reminders, reports."""
from __future__ import annotations

import datetime as dt
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.fleet import defaults
from modules.fleet import settings as conf
from modules.fleet.models import Delivery, Driver, FuelEntry, Round, Vehicle
from modules.fleet.selectors import (
    report_compliance,
    report_costs,
    report_deliveries,
    report_rounds,
    visible_deliveries,
    visible_rounds,
    visible_vehicles,
)
from modules.fleet.services import deliveries as dlv
from modules.fleet.services import followup, usage
from modules.fleet.services import rounds as rnd
from modules.fleet.services import vehicles as veh
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

TODAY = timezone.localdate()
PNG = "data:image/png;base64,iVBORw0KGgo="


def test_defaults_and_checks(co):
    assert defaults.install(co.ent) == {"vehicle_types": 0, "document_types": 0}
    assert co.types["truck"].licence_category == "C" and co.docs["insurance"].mandatory
    assert conf.patterns_valid(co.ent.id) and conf.has_types(co.ent.id)
    assert not conf.has_vehicle(co.ent.id) and not conf.has_driver(co.ent.id)


def test_f02_vehicle_rules(co):
    v = co.vehicle(plate="lt  123 ab")
    assert v.plate == "LT 123 AB" and v.odometer == 10000 and conf.has_vehicle(co.ent.id)
    with pytest.raises(ValidationError, match="already used"):
        co.vehicle(plate="LT 123 AB")
    with pytest.raises(ValidationError, match="VIN"):
        co.vehicle(plate="CE 1", vin="12345")
    with pytest.raises(PermissionDenied):
        veh.create_vehicle(actor=co.dispatcher, entity_id=co.ent.id, plate="X 1", type_id=co.types["van"].id)
    veh.set_availability(actor=co.manager, vehicle=v, available=False, reason="Embrayage")
    assert v.status == "unavailable"
    with pytest.raises(ValidationError, match="Say why"):
        veh.set_availability(actor=co.manager, vehicle=v, available=False)


def test_rg03_rg04_rg05_assignment_checks(co):
    co.driver(co.alice)
    co.driver(co.bruno, categories="B,C", expires=TODAY - dt.timedelta(days=1))
    alice, bruno = Driver.objects.get(user=co.alice), Driver.objects.get(user=co.bruno)
    no_papers = co.vehicle(plate="NP 1", papers=False)
    with pytest.raises(ValidationError, match="Documents missing or expired"):
        rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=no_papers.pk,
                         driver_id=alice.pk)
    with mock.patch("modules.fleet.services.rounds.conf.block_expired", return_value=False):  # P08 off
        r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=no_papers.pk,
                             driver_id=alice.pk)
    assert r.number == f"TRN-{TODAY.year}-0001"
    truck = co.vehicle(plate="TR 1", type_code="truck")
    with pytest.raises(ValidationError, match="licence"):
        rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=truck.pk,
                         driver_id=bruno.pk)                         # expired
    van = co.vehicle(plate="VN 2")
    with pytest.raises(ValidationError, match="driver already has a round"):
        rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk, driver_id=alice.pk)
    veh.save_driver(actor=co.manager, entity_id=co.ent.id, user_id=co.bruno.pk, licence_categories="B",
                    licence_expires_on=TODAY + dt.timedelta(days=100))
    with pytest.raises(ValidationError, match="not valid for this vehicle"):
        rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=truck.pk,
                         driver_id=bruno.pk)                         # truck needs C
    with mock.patch("modules.fleet.services.rounds.conf.block_expired", return_value=False), \
            pytest.raises(ValidationError, match="vehicle already has a round"):
        rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=no_papers.pk,
                         driver_id=bruno.pk)
    with pytest.raises(ValidationError, match="planned or ongoing round"):
        veh.retire_vehicle(actor=co.manager, vehicle=no_papers, reason="Vendu")


def test_rg06_capacity(co):
    van = co.vehicle()                                                # 1200 kg by type
    d1, d2 = co.delivery(weight=800), co.delivery(name="Pharmacie", weight=500)
    r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk,
                         driver_id=co.driver(co.alice).pk, delivery_ids=[d1.pk])
    with pytest.raises(ValidationError, match="exceeds the capacity"):
        rnd.add_deliveries(actor=co.dispatcher, round_=r, delivery_ids=[d2.pk])
    with pytest.raises(ValidationError, match="exceeds the capacity"):
        dlv.update_delivery(actor=co.dispatcher, delivery=Delivery.objects.get(pk=d1.pk), weight_kg="1300")
    other_day = co.delivery(on=TODAY + dt.timedelta(days=1), weight=1)
    with pytest.raises(ValidationError, match="another day"):
        rnd.add_deliveries(actor=co.dispatcher, round_=r, delivery_ids=[other_day.pk])


def test_f10_f11_round_flow(co, django_capture_on_commit_callbacks):
    van = co.vehicle()
    alice = co.driver(co.alice)
    d1, d2, d3 = co.delivery(), co.delivery(name="Pharmacie du Port"), co.delivery(name="Hôtel Akwa")
    assert d1.number == f"LIV-{TODAY.year}-00001" and len(d1.tracking_code) == 16
    with mock.patch("modules.fleet.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk,
                             driver_id=alice.pk, delivery_ids=[d1.pk, d2.pk, d3.pk])
    planned = [c.args for c in pub.call_args_list if c.args[0] == "fleet.round_planned"][0][1]
    assert planned["recipient_ids"] == [co.alice.pk] and "Ndoumbè" not in planned["title"]
    rnd.reorder(actor=co.dispatcher, round_=r, delivery_ids=[d3.pk, d1.pk, d2.pk])
    assert Delivery.objects.get(pk=d3.pk).sequence == 1
    with pytest.raises(PermissionDenied):
        rnd.start_round(actor=co.bruno, round_=r, start_km=10010)
    with pytest.raises(ValidationError, match="cannot be lower"):
        rnd.start_round(actor=co.alice, round_=r, start_km=9000)
    rnd.start_round(actor=co.alice, round_=r, start_km=10010)
    d1.refresh_from_db()
    assert d1.status == "out"
    with pytest.raises(ValidationError, match="who receives"):
        dlv.deliver(actor=co.alice, delivery=d1, received_by="")
    with pytest.raises(ValidationError, match="Invalid signature"):
        dlv.deliver(actor=co.alice, delivery=d1, received_by="M. Eko", signature="data:image/jpeg;base64,xx")
    d1 = dlv.deliver(actor=co.alice, delivery=d1, received_by="M. Eko", signature=PNG)
    assert d1.status == "delivered" and len(d1.proof_hash) == 64 and d1.attempts == 1
    with pytest.raises(ValidationError, match="Explain"):
        dlv.fail(actor=co.alice, delivery=Delivery.objects.get(pk=d2.pk), reason="other")
    with mock.patch("modules.fleet.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        dlv.fail(actor=co.alice, delivery=Delivery.objects.get(pk=d2.pk), reason="absent")
    assert pub.call_args.args[1]["recipient_ids"] == sorted({co.manager.pk, co.dispatcher.pk})
    with pytest.raises(ValidationError, match="before returning"):
        rnd.complete_round(actor=co.alice, round_=r, end_km=10080)
    dlv.deliver(actor=co.alice, delivery=Delivery.objects.get(pk=d3.pk), received_by="Réception")
    with pytest.raises(ValidationError, match="return odometer"):
        rnd.complete_round(actor=co.alice, round_=r, end_km=10000)
    r = rnd.complete_round(actor=co.alice, round_=r, end_km=10085)
    van.refresh_from_db()
    assert r.status == "completed" and van.odometer == 10085
    rep = report_deliveries(co.ent.id, TODAY, TODAY)
    assert rep["delivered"] == 2 and rep["failed"] == 1 and rep["success_rate"] == 66.7 and rep["by_reason"] == {
        "absent": 1}
    assert report_rounds(co.ent.id, TODAY, TODAY) == {"completed": 1, "km": 75, "deliveries": 3, "per_round": 3.0,
                                                      "km_per_round": 75.0}


def test_p10_signature_and_rg12_attempts(co):
    van, alice = co.vehicle(), co.driver(co.alice)
    d = co.delivery()
    r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk, driver_id=alice.pk,
                         delivery_ids=[d.pk])
    rnd.start_round(actor=co.dispatcher, round_=r, start_km=10000)
    with mock.patch("modules.fleet.services.deliveries.conf.require_signature", return_value=True):
        with pytest.raises(ValidationError, match="signature is required"):
            dlv.deliver(actor=co.alice, delivery=Delivery.objects.get(pk=d.pk), received_by="X")
    d = dlv.fail(actor=co.alice, delivery=Delivery.objects.get(pk=d.pk), reason="address")
    with mock.patch("modules.fleet.services.deliveries.conf.max_attempts", return_value=1):
        with pytest.raises(ValidationError, match="maximum number of attempts"):
            dlv.reschedule(actor=co.dispatcher, delivery=d, planned_on=TODAY + dt.timedelta(days=1))
    d = dlv.reschedule(actor=co.dispatcher, delivery=d, planned_on=TODAY + dt.timedelta(days=1))
    assert d.status == "pending" and d.round is None and d.attempts == 1
    with pytest.raises(InvalidTransition):
        dlv.deliver(actor=co.dispatcher, delivery=d, received_by="X")
    assert dlv.cancel_delivery(actor=co.dispatcher, delivery=d, reason="Commande annulée").status == "cancelled"


def test_cancel_round_releases_deliveries(co):
    van, alice = co.vehicle(), co.driver(co.alice)
    d = co.delivery()
    r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk, driver_id=alice.pk,
                         delivery_ids=[d.pk])
    with pytest.raises(ValidationError, match="at least one"):
        rnd.start_round(actor=co.alice, round_=rnd.create_round(
            actor=co.dispatcher, entity_id=co.ent.id, date=TODAY + dt.timedelta(1), vehicle_id=van.pk,
            driver_id=alice.pk), start_km=10000)
    rnd.cancel_round(actor=co.dispatcher, round_=r, reason="Panne")
    d.refresh_from_db()
    assert d.status == "pending" and d.round is None and Round.objects.get(pk=r.pk).status == "cancelled"


def test_f06_fuel_and_anomaly(co, django_capture_on_commit_callbacks):
    van = co.vehicle(reference_consumption="10")
    usage.add_fuel(actor=co.manager, vehicle=van, litres=50, amount=42000, odometer=10100)
    e2 = usage.add_fuel(actor=co.manager, vehicle=van, litres=40, amount=33600, odometer=10500)
    assert e2.consumption == 10 and not e2.anomaly
    with mock.patch("modules.fleet.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        e3 = usage.add_fuel(actor=co.manager, vehicle=van, litres=56, amount=47000, odometer=10900)  # 14 L/100
    assert e3.consumption == 14 and e3.anomaly and pub.call_args.args[0] == "fleet.fuel_anomaly"
    with pytest.raises(ValidationError, match="cannot be lower"):
        usage.add_fuel(actor=co.manager, vehicle=van, litres=10, amount=1, odometer=10000)
    with pytest.raises(PermissionDenied):                                 # not her vehicle today
        usage.add_fuel(actor=co.alice, vehicle=van, litres=10, amount=8400, odometer=11000)
    rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk,
                     driver_id=co.driver(co.alice).pk)
    assert usage.add_fuel(actor=co.alice, vehicle=van, litres=10, amount=8400, odometer=11000).driver == co.alice
    usage.add_expense(actor=co.manager, vehicle=van, kind="toll", amount=2000)
    i = usage.report_incident(actor=co.alice, vehicle=van, kind="breakdown", description="Pneu crevé", cost=15000)
    usage.close_incident(actor=co.manager, incident=i, note="Réparé")
    costs = report_costs(co.ent.id, TODAY, TODAY)
    row = costs["rows"][0]
    assert row["fuel"] == 131000 and row["expenses"] == 2000 and row["incidents"] == 15000 and row["km"] == 1000
    assert row["cost_per_km"] == 148 and FuelEntry.objects.count() == 4


def test_f08_service_and_f13_reminders(co, django_capture_on_commit_callbacks):
    van = co.vehicle(papers=False)
    for code, days in (("insurance", 7), ("inspection", 200), ("registration", 900), ("road_tax", 100)):
        veh.add_document(actor=co.manager, vehicle=van, type_id=co.docs[code].id,
                         expires_on=TODAY + dt.timedelta(days=days))
    s = veh.save_service(actor=co.manager, vehicle=van, label="Vidange", interval_km=10000, last_done_km=500)
    assert s.next_due_km == 10500 and s.next_due_on is None             # within P06 = 500 km
    co.driver(co.alice, expires=TODAY + dt.timedelta(days=30))
    with mock.patch("modules.fleet.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        assert followup.daily() == {"expiring": 1, "expired": 0, "licences": 1, "services": 1,
                                    "positions_purged": 0}
        assert followup.daily() == {"expiring": 0, "expired": 0, "licences": 0, "services": 0,
                                    "positions_purged": 0}
    lic = [c.args[1] for c in pub.call_args_list if c.args[0] == "fleet.licence_expiring"][0]
    assert co.alice.pk in lic["recipient_ids"] and co.manager.pk in lic["recipient_ids"]
    assert followup.daily(TODAY + dt.timedelta(days=8))["expired"] == 1
    s = veh.service_done(actor=co.manager, service=s, km=10600, cost=60000)
    assert s.next_due_km == 20600 and Vehicle.objects.get(pk=van.pk).odometer == 10600
    comp = report_compliance(co.ent.id, TODAY + dt.timedelta(days=8))
    assert [x["document"] for x in comp["documents_expired"]] == ["Insurance"] and not comp["services_due"]


def test_visibility_and_tracking(co):
    van, alice = co.vehicle(), co.driver(co.alice)
    co.driver(co.bruno)
    d = co.delivery()
    r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=TODAY, vehicle_id=van.pk, driver_id=alice.pk,
                         delivery_ids=[d.pk])
    assert r in visible_rounds(co.alice) and r not in visible_rounds(co.bruno) and r in visible_rounds(co.management)
    assert d in visible_deliveries(co.alice) and d not in visible_deliveries(co.bruno)
    assert van not in visible_vehicles(co.alice) and van not in visible_vehicles(co.outsider)
    t = dlv.track(d.tracking_code.lower())
    assert t["status"] == "planned" and "Ndoumbè" not in str(t) and "Joss" not in str(t)
    with mock.patch("modules.fleet.services.deliveries.conf.tracking_enabled", return_value=False):
        assert dlv.track(d.tracking_code) is None
