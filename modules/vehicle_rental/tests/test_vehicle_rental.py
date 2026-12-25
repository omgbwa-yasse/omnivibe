"""Module 63 v0.2: availability, pricing (seasons, bands, options, one-way), drivers, check-out/in, damages within
the excess, deposits, extensions, fines, transfers, downtimes and the garage, incidents, reports, API and rights."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.vehicle_rental import services as s
from modules.vehicle_rental.models import (
    AdditionalDriver,
    Agreement,
    Branch,
    BranchRoute,
    Category,
    Damage,
    Deposit,
    Downtime,
    Driver,
    Extra,
    FleetVehicle,
    Inspection,
    RentalExtra,
    Reservation,
    Season,
    TrafficFine,
    Transfer,
    VehicleDocument,
)
from modules.vehicle_rental.workflows import (
    agreement_flow,
    fine_flow,
    fleet_flow,
    incident_flow,
    reservation_flow,
    transfer_flow,
)
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import UserFactory, contact
from omni.vertical import BusinessRuleError, InvalidTransition
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

T0 = (timezone.now() + dt.timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
DRIVER = {"driver_name": "Awa Bello", "driver_birth_date": "1990-05-01", "licence_number": "CM-123",
          "licence_expires": "2035-01-01"}


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("vehicle_rental")
    w.eco = Category.objects.get(entity=w.a, code="eco")
    w.car = FleetVehicle.objects.create(entity=w.a, plate="CE-001", category=w.eco, make="Kia",
                                        insurance_until=dt.date(2040, 1, 1))
    VehicleDocument.objects.create(entity=w.a, vehicle=w.car, kind="insurance", valid_until=dt.date(2040, 1, 1))
    w.customer = contact(w.a, "Awa Bello", kind="person")
    w.driver = Driver.objects.create(entity=w.a, full_name="Awa Bello", birth_date=dt.date(1990, 5, 1),
                                     licence_number="CM-123", licence_issued=dt.date(2010, 1, 1),
                                     licence_expires=dt.date(2035, 1, 1), contact=w.customer)
    w.capture = django_capture_on_commit_callbacks
    return w


def setp(w, key, value):
    set_setting("vehicle_rental", key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def reserve(w, start=T0, days=3, **kw):
    return Reservation.objects.create(entity=w.a, customer=w.customer, category=w.eco, start=start,
                                      end=start + dt.timedelta(days=days), **kw)


def agreement(w, days=3, **kw):
    a = Agreement(entity=w.a, customer=w.customer, vehicle=w.car, driver=w.driver, planned_start=T0,
                  planned_end=T0 + dt.timedelta(days=days), **kw)
    s.validate_agreement(a)
    a.save()
    return a


def out(w, a, km=10000, fuel=8):
    Inspection.objects.create(entity=w.a, agreement=a, kind="out", km=km, fuel_eighths=fuel, signed_by_customer=True)
    return agreement_flow.run(a, "open", actor=w.manager)


def back(w, a, km, fuel=8, hours=72, damages=()):
    Inspection.objects.create(entity=w.a, agreement=a, kind="in", km=km, fuel_eighths=fuel, damages=list(damages))
    return agreement_flow.run(a, "return", actor=w.manager,
                              data={"in_at": (a.out_at + dt.timedelta(hours=hours)).isoformat()})


def test_contract_defaults(w):
    assert_contract("vehicle_rental")
    assert_defaults_idempotent("vehicle_rental", w.a)
    assert Extra.objects.filter(entity=w.a, kind="insurance").count() == 2


def test_rg01_no_double_booking_nor_during_downtime(w):
    r1 = reservation_flow.run(reserve(w), "confirm", actor=w.manager)
    assert r1.vehicle_id == w.car.pk
    with pytest.raises(BusinessRuleError, match="RG01"):
        reservation_flow.run(reserve(w, T0 + dt.timedelta(days=1)), "confirm", actor=w.manager)
    s.start_downtime(w.car, kind="service", reason="Vidange", actor=w.manager,
                     expected_end=(T0 + dt.timedelta(days=6)).date())
    with pytest.raises(BusinessRuleError, match="RG01"):
        reservation_flow.run(reserve(w, T0 + dt.timedelta(days=5)), "confirm", actor=w.manager)


def test_rg02_rg11_driver_checks(w):
    young = Driver.objects.create(entity=w.a, full_name="Jeune", birth_date=dt.date(2010, 1, 1), licence_number="Y1",
                                  licence_expires=dt.date(2040, 1, 1))
    with pytest.raises(BusinessRuleError, match="RG02"):
        s.check_driver(young, w.eco, T0, T0 + dt.timedelta(days=1))
    novice = Driver.objects.create(entity=w.a, full_name="Novice", birth_date=dt.date(1990, 1, 1),
                                   licence_number="N1", licence_issued=timezone.localdate() - dt.timedelta(days=200),
                                   licence_expires=dt.date(2040, 1, 1))
    with pytest.raises(BusinessRuleError, match="RG11"):
        s.check_driver(novice, w.eco, T0, T0 + dt.timedelta(days=1))
    s.refuse_driver(w.driver, w.manager, {"reason": "Impayés"})
    with pytest.raises(BusinessRuleError, match="RG11"):
        agreement(w)


def test_rg08_seasons_and_duration_bands(w):
    Season.objects.create(entity=w.a, code="high", name="Haute saison", starts_on=T0.date(),
                          ends_on=(T0 + dt.timedelta(days=1)).date(), multiplier=Decimal("120"))
    # 2 days at 30 000 + 1 day at 25 000
    assert s.rental_price(w.eco, T0, 3) == Decimal("85000")
    Season.objects.all().delete()
    # 7 days: 175 000 − 10 %
    assert s.rental_price(w.eco, T0, 7) == Decimal("157500")


def test_rg09_rg10_quote_options_and_one_way(w):
    a1 = Branch.objects.create(entity=w.a, code="dla", name="Douala")
    a2 = Branch.objects.create(entity=w.a, code="yde", name="Yaoundé")
    gps = Extra.objects.get(entity=w.a, code="gps")
    cdw = Extra.objects.get(entity=w.a, code="cdw")
    with pytest.raises(BusinessRuleError, match="RG10"):
        s.quote(category=w.eco, start=T0, end=T0 + dt.timedelta(days=12), branch_out_id=a1.pk, branch_in_id=a2.pk)
    BranchRoute.objects.create(entity=w.a, origin=a1, destination=a2, fee=Decimal("30000"))
    q = s.quote(category=w.eco, start=T0, end=T0 + dt.timedelta(days=12), extras=[gps, cdw], branch_out_id=a1.pk,
                branch_in_id=a2.pk)
    # GPS capped at 10 days, CDW 12 days, excess lowered by the insurance
    assert q["options"] == Decimal("40000") + Decimal("90000")
    assert q["one_way_fee"] == Decimal("30000") and q["excess"] == Decimal("100000")


def test_full_rental_rg03_rg04_rg05_rg06_rg13(w):
    res = reservation_flow.run(reserve(w), "confirm", actor=w.manager)
    reservation_flow.run(res, "convert", actor=w.manager, data=DRIVER)
    a = Agreement.objects.get(reservation=res)
    assert a.driver_id == w.driver.pk
    with pytest.raises(BusinessRuleError, match="RG05"):
        agreement_flow.run(a, "open", actor=w.manager)
    a = out(w, a)
    assert FleetVehicle.objects.get(pk=w.car.pk).status == "rented" and a.deposit == Decimal("150000")
    dep = Deposit.objects.get(agreement=a)
    assert dep.status == "held" and dep.method == "card"
    a = back(w, a, 10700, fuel=6, hours=73, damages=[{"zone": "rétroviseur", "new": True, "cost": 20000}])
    assert a.days == 3 and a.extra_km == 100
    assert a.rental_amount == Decimal("75000") and a.extras_amount == Decimal("47000")   # 15 000 + 12 000 + 20 000
    assert a.invoice.state == "posted"
    assert Damage.objects.get(agreement=a).status == "charged"
    car = FleetVehicle.objects.get(pk=w.car.pk)
    assert (car.status, car.mileage, car.fuel_eighths) == ("available", 10700, 6)
    dep.refresh_from_db()
    assert dep.release_due == timezone.localdate() + dt.timedelta(days=7)


def test_rg14_damages_capped_by_excess(w):
    cdw = Extra.objects.get(entity=w.a, code="cdw")
    a = agreement(w)
    RentalExtra.objects.create(entity=w.a, agreement=a, extra=cdw, unit_price=cdw.price)
    a = out(w, a)
    assert a.excess == Decimal("100000")
    a = back(w, a, 10100, damages=[{"zone": "aile", "new": True, "cost": 250000}])
    d = Damage.objects.get(agreement=a)
    assert d.charged_amount == Decimal("100000") and a.options_amount == Decimal("22500")
    extra = Damage.objects.create(entity=w.a, vehicle=w.car, agreement=a, zone="jante", cost=Decimal("25000"))
    with pytest.raises(BusinessRuleError, match="RG14"):
        s.charge_damage(extra, w.manager, {})
    s.waive_damage(extra, w.manager, {"reason": "Usure normale"})
    assert Damage.objects.get(pk=extra.pk).status == "waived"


def test_rg13_deposit_release_and_retain(w):
    a = back(w, out(w, agreement(w)), 10100)
    dep = Deposit.objects.get(agreement=a)
    fine = TrafficFine.objects.create(entity=w.a, vehicle=w.car, offence_at=a.out_at + dt.timedelta(hours=5),
                                      reference="PV-1", amount=Decimal("25000"))
    s.validate_fine(fine)
    fine.save()
    with pytest.raises(BusinessRuleError, match="RG13"):
        s.release_deposit(dep, w.manager, {})
    with pytest.raises(BusinessRuleError, match="RG13"):
        s.retain_deposit(dep, w.manager, {"amount": "999999", "reason": "PV"})
    s.retain_deposit(dep, w.manager, {"amount": "25000", "reason": "Contravention PV-1"})
    dep.refresh_from_db()
    assert (dep.status, dep.retained_amount) == ("retained", Decimal("25000"))


def test_rg15_extension(w):
    a = out(w, agreement(w))
    reserve(w, T0 + dt.timedelta(days=5), vehicle=w.car)
    s.extend(a, w.manager, {"new_end": (T0 + dt.timedelta(days=4)).isoformat()})
    assert a.extensions.count() == 1
    with pytest.raises(BusinessRuleError, match="RG15"):
        s.extend(a, w.manager, {"new_end": (T0 + dt.timedelta(days=6)).isoformat()})


def test_rg16_fines_matched_and_recharged(w):
    a = back(w, out(w, agreement(w)), 10100)
    f = TrafficFine(entity=w.a, vehicle=w.car, offence_at=a.out_at + dt.timedelta(hours=3), reference="PV-9",
                    amount=Decimal("25000"))
    s.validate_fine(f)
    f.save()
    assert f.agreement_id == a.pk
    f = fine_flow.run(f, "recharge", actor=w.manager)
    assert f.admin_fee == Decimal("5000") and f.invoice.customer_id == w.customer.pk
    lone = TrafficFine(entity=w.a, vehicle=w.car, offence_at=a.in_at + dt.timedelta(days=3), reference="PV-10",
                       amount=Decimal("10000"))
    s.validate_fine(lone)
    lone.save()
    with pytest.raises(BusinessRuleError, match="RG16"):
        fine_flow.run(lone, "recharge", actor=w.manager)


def test_rg17_transfer_and_branch_check(w):
    dla = Branch.objects.create(entity=w.a, code="dla", name="Douala")
    yde = Branch.objects.create(entity=w.a, code="yde", name="Yaoundé")
    FleetVehicle.objects.filter(pk=w.car.pk).update(branch=dla, mileage=5000)
    w.car.refresh_from_db()
    t = Transfer(entity=w.a, vehicle=w.car, origin=yde, destination=dla, planned_at=T0)
    with pytest.raises(BusinessRuleError, match="RG17"):
        s.validate_transfer(t)
    t = Transfer.objects.create(entity=w.a, vehicle=w.car, origin=dla, destination=yde, planned_at=T0)
    t = transfer_flow.run(t, "depart", actor=w.manager)
    assert FleetVehicle.objects.get(pk=w.car.pk).status == "transfer"
    transfer_flow.run(t, "arrive", actor=w.manager, data={"km": 5250})
    car = FleetVehicle.objects.get(pk=w.car.pk)
    assert (car.status, car.branch_id, car.mileage) == ("available", yde.pk, 5250)
    a = agreement(w, branch_out=dla)
    with pytest.raises(BusinessRuleError, match="RG17"):
        out(w, a)


def test_rg12_documents_block_departure(w):
    VehicleDocument.objects.create(entity=w.a, vehicle=w.car, kind="inspection",
                                   valid_until=(T0 + dt.timedelta(days=1)).date())
    with pytest.raises(BusinessRuleError, match="RG12"):
        out(w, agreement(w))


def test_rg18_downtime_to_garage_and_back(w):
    from modules.garage.models import RepairOrder
    from modules.garage.workflows import order_flow

    v = fleet_flow.run(w.car, "maintenance", actor=w.manager, data={"reason": "Bruit de freins", "kind": "repair"})
    assert v.status == "maintenance"
    d = Downtime.objects.get(vehicle=w.car, status="open")
    order = RepairOrder.objects.get(number=d.garage_order_ref)
    assert order.source_ref == f"vehicle_rental.downtime:{d.pk}"
    with w.capture(execute=True):
        s.on_garage_delivered("garage.order.delivered", {"entity_id": w.a.pk, "number": order.number})
    assert Downtime.objects.get(pk=d.pk).status == "closed"
    assert FleetVehicle.objects.get(pk=w.car.pk).status == "available"
    assert order_flow   # the garage flow exists (delivery emits the event consumed here)


def test_incident_needs_police_report_and_insurer(w):
    from modules.vehicle_rental.models import Incident

    i = Incident.objects.create(entity=w.a, vehicle=w.car, kind="accident", occurred_at=timezone.now(),
                                description="Choc arrière")
    with pytest.raises(BusinessRuleError, match="RG18"):
        incident_flow.run(i, "to_insurer", actor=w.manager, data={"insurer_ref": "SIN-1"})
    i.police_report = "PV-77"
    i.save()
    i = incident_flow.run(i, "to_insurer", actor=w.manager, data={"insurer_ref": "SIN-1"})
    i = incident_flow.run(i, "close", actor=w.manager, data={"reason": "Indemnisé", "insurer_paid": "400000"})
    assert i.insurer_paid == Decimal("400000")


def test_additional_driver_checked(w):
    a = agreement(w)
    young = Driver.objects.create(entity=w.a, full_name="Jeune", birth_date=dt.date(2010, 1, 1), licence_number="Y2",
                                  licence_expires=dt.date(2040, 1, 1))
    with pytest.raises(BusinessRuleError, match="RG02"):
        s.validate_additional(AdditionalDriver(entity=w.a, agreement=a, driver=young))


def test_daily_expires_alerts_and_releases(w):
    r = reserve(w)
    Reservation.objects.filter(pk=r.pk).update(created_at=timezone.now() - dt.timedelta(hours=30))
    a = back(w, out(w, agreement(w)), 10100)
    Deposit.objects.filter(agreement=a).update(release_due=timezone.localdate())
    with w.capture(execute=True):
        out_ = s.daily(w.a.pk)
    assert out_["expired"] == 1 and out_["released"] == 1
    assert Reservation.objects.get(pk=r.pk).status == "cancelled"


def test_reports(w):
    back(w, out(w, agreement(w)), 10100)
    start, end = timezone.now() - dt.timedelta(days=30), timezone.now() + dt.timedelta(days=30)
    rows = s.revenue(entity_id=w.a.pk, start=start, end=end)
    assert rows[0]["agreements"] == 1 and rows[0]["amount"] > 0
    assert s.damage_recovery(entity_id=w.a.pk, start=start, end=end)["damages"] == 0
    assert s.availability(entity_id=w.a.pk, day=timezone.localdate())[0]["fleet"] >= 1


def test_settings_p11_charge_beyond_excess(w):
    setp(w, "damages.charge_beyond_excess", True)
    a = back(w, out(w, agreement(w)), 10100, damages=[{"zone": "porte", "new": True, "cost": 500000}])
    assert Damage.objects.get(agreement=a).charged_amount == Decimal("500000")


def test_forbidden_transitions_and_rights(w):
    a = agreement(w)
    with pytest.raises(InvalidTransition):
        agreement_flow.run(a, "return", actor=w.manager)
    with pytest.raises(PermissionDenied):
        agreement_flow.run(a, "cancel", actor=w.nobody, data={"reason": "x"})


def test_api_isolation_and_masked_actions(w):
    assert w.api.get("/api/v1/vehicle_rental/vehicles").json()["total"] == 1
    assert w.api.patch(f"/api/v1/vehicle_rental/vehicles/{w.car.pk}", {"status": "retired"},
                       format="json").json()["status"] == "available"
    assert w.api_b.get(f"/api/v1/vehicle_rental/vehicles/{w.car.pk}").status_code == 404
    assert w.api_nobody.get("/api/v1/vehicle_rental/reservations").json()["total"] == 0
    a = back(w, out(w, agreement(w)), 10100)
    dep = Deposit.objects.get(agreement=a)
    r = w.api_nobody.post(f"/api/v1/vehicle_rental/deposits/{dep.pk}/release", {}, format="json")
    assert r.status_code in (403, 404)
