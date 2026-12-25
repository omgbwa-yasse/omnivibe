"""Module 49 Garage v0.2: one test per rule (RG01–RG20) and per acceptance criterion of docs/02."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.garage import services as s
from modules.garage.models import (
    Bay,
    Booking,
    CourtesyLoan,
    CourtesyVehicle,
    Job,
    LabourRate,
    Operation,
    PartRequest,
    Quote,
    RecallCampaign,
    RepairLine,
    RepairOrder,
    ServicePlan,
    ServiceReminder,
    Sublet,
    Vehicle,
    Warranty,
    WarrantyClaim,
)
from modules.garage.workflows import booking_flow, claim_flow, order_flow
from modules.stock.services import available
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, contact, holder
from omni.vertical_testing import (
    assert_contract,
    assert_defaults_idempotent,
    assert_isolated,
    module_perms,
    product,
    stock_in,
    world,
)

TODAY = timezone.localdate()


@pytest.fixture
def w(db):
    w = world("garage")
    w.customer = contact(w.a, "Jean Mbarga", kind="person")
    w.car = Vehicle.objects.create(entity=w.a, customer=w.customer, plate="LT-123-AB", make="Toyota",
                                   model="Corolla", year=2018, vin="JTDBR32E720123456")
    w.filter = coded(product(w.a, "Filtre à huile", price="8000", cost="5000"), "FLT")
    stock_in(w.a, w.filter, 10)
    w.order = s.new_order(vehicle=w.car, complaint="Vidange et bruit au freinage", mileage=85000, actor=w.manager)
    w.meca = LabourRate.objects.get(entity=w.a, code="meca")
    w.oil = Operation.objects.get(entity=w.a, code="vidange")
    w.tech = holder(PositionFactory(unit=w.unit, title="Mécanicien"), *module_perms("garage"))
    w.controller = holder(PositionFactory(unit=w.unit, title="Chef d'atelier"), *module_perms("garage"))
    return w


def coded(p, code):
    type(p).objects.filter(pk=p.pk).update(code=code)
    p.code = code
    return p


def job(w, op=None, hours=None, order=None, **kw):
    j = Job(entity=w.a, order=order or w.order, operation=op, description=kw.pop("description", ""),
            **({"standard_hours": D(hours)} if hours else {}), **kw)
    s.validate_job(j)
    j.save()
    return j


def part(w, prod, qty, order=None):
    line = RepairLine(entity=w.a, order=order or w.order, kind="part", product=prod, description=prod.name,
                      quantity=D(qty))
    s.validate_line(line)
    line.save()
    return line


def run(order, action, actor, **data):
    return order_flow.run(order, action, actor=actor, data=data)


def work_done(w, order=None, total_hours="0.8"):
    """Approved, started, one job clocked and finished, order finished."""
    o = order or w.order
    j = job(w, w.oil, order=o)
    if o.total >= D("50000") or s.recompute(o) >= D("50000"):
        o = run(o, "quote", w.manager)
        o = run(o, "approve", w.manager)
    o = run(o, "start", w.manager)
    s.clock_in(j, w.tech, {})
    s.clock_out(j, w.tech, {"finished": True})
    return run(o, "finish", w.manager)


# ── Contract, defaults, references ────────────────────────────────────────────────────────────


def test_contract_and_defaults(w):
    assert_contract("garage")
    assert_defaults_idempotent("garage", w.a)
    assert Operation.objects.filter(entity=w.a).count() >= 9
    assert ServicePlan.objects.get(entity=w.a, code="standard").items.count() == 4


def test_rg20_vin_and_plate(w):
    v = Vehicle(entity=w.a, customer=w.customer, plate=" ce 117 bk ", make="Hyundai", vin="KMHJ381ABHU65432O")
    with pytest.raises(ValidationError):
        s.validate_vehicle(v)                                  # an O is not allowed in a VIN
    v.vin = "1M8GDM9AXKP042788"
    set_setting("garage", "vin.check_digit", True, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    s.validate_vehicle(v)                                      # valid check digit (X)
    assert v.plate == "CE-117-BK"
    v.vin = "1M8GDM9A1KP042788"
    with pytest.raises(ValidationError):
        s.validate_vehicle(v)


def test_rg01_mileage_never_goes_down(w):
    work_done(w)
    with pytest.raises(ValidationError):
        s.validate_order(RepairOrder(entity=w.a, vehicle=w.car, date_in=TODAY, mileage_in=1000, complaint="x"))


# ── Jobs, quotes, approval ────────────────────────────────────────────────────────────────────


def test_f07_job_from_catalogue_bills_standard_time(w):
    j = job(w, w.oil)
    line = RepairLine.objects.get(job=j)
    assert j.description == w.oil.name and j.standard_hours == D("0.8")
    assert line.unit_price == w.meca.hourly_rate and line.amount == D("8000.00")
    Job.objects.filter(pk=j.pk).update(standard_hours=D("1.5"))
    j.refresh_from_db()
    j.save()
    assert RepairLine.objects.get(job=j).quantity == D("1.5")
    s.cancel_job(j, w.manager, {})
    assert not RepairLine.objects.filter(job=j).exists()


def test_rg03_quote_required_above_threshold(w):
    job(w, Operation.objects.get(entity=w.a, code="distribution"))     # 4 h × 10 000 = 40 000
    part(w, w.filter, 2)                                                  # + 16 000 → 56 000
    with pytest.raises(ValidationError):
        run(w.order, "start", w.manager)
    o = run(w.order, "quote", w.manager)
    q = o.quotes.get()
    assert q.version == 1 and q.total == D("56000.00") and len(q.lines) == 2
    o = run(o, "approve", w.manager, accepted_by="Jean Mbarga")
    assert Quote.objects.get(pk=q.pk).accepted_by == "Jean Mbarga"
    assert run(o, "start", w.manager).status == "in_progress"


def test_rg03_small_job_starts_without_quote(w):
    job(w, w.oil)
    assert run(w.order, "start", w.manager).status == "in_progress"


def test_rg08_versions_and_expiry(w):
    job(w, w.oil)
    o = run(w.order, "quote", w.manager)
    s.requote(o, w.manager, {})
    v1, v2 = o.quotes.order_by("version")
    assert (v1.status, v2.status) == ("superseded", "sent")
    Quote.objects.filter(pk=v2.pk).update(valid_until=TODAY - dt.timedelta(days=1))
    with pytest.raises(ValidationError):
        run(o, "approve", w.manager)
    assert s.daily(entity_id=w.a.pk)["quotes_expired"] == 1
    with pytest.raises(ValidationError):
        s.accept_quote(Quote.objects.get(pk=v1.pk), w.manager, {})


def test_rg09_extra_work_needs_a_new_accepted_quote(w):
    job(w, Operation.objects.get(entity=w.a, code="distribution"))
    part(w, w.filter, 2)
    o = run(run(run(w.order, "quote", w.manager), "approve", w.manager), "start", w.manager)
    job(w, Operation.objects.get(entity=w.a, code="freins_av"))           # + 12 000 > 10 % of 56 000
    Job.objects.filter(order=o).update(status="done")
    with pytest.raises(ValidationError):
        run(o, "finish", w.manager)
    r = s.requote(o, w.manager, {})
    s.accept_quote(Quote.objects.get(pk=r["quote"]), w.manager, {"accepted_by": "Jean Mbarga"})
    assert run(o, "finish", w.manager).status == "done"


# ── Clocking, bays, parts, sublet ─────────────────────────────────────────────────────────────


def test_rg10_one_running_clock_and_jobs_closed(w):
    j1, j2 = job(w, w.oil), job(w, Operation.objects.get(entity=w.a, code="filtres"))
    o = run(w.order, "start", w.manager)
    s.clock_in(j1, w.tech, {})
    with pytest.raises(ValidationError):
        s.clock_in(j2, w.tech, {})
    with pytest.raises(ValidationError):
        s.finish_job(j1, w.tech, {})                               # clock out first
    s.clock_out(j1, w.tech, {})
    s.finish_job(j1, w.tech, {})
    with pytest.raises(ValidationError):
        run(o, "finish", w.manager)                                # j2 still to do
    s.cancel_job(j2, w.manager, {})
    assert run(o, "finish", w.manager).status == "done"


def test_rg11_one_order_per_bay(w):
    bay = Bay.objects.get(entity=w.a, code="pont1")
    RepairOrder.objects.filter(pk=w.order.pk).update(bay=bay)
    run(w.order, "start", w.manager)
    other = s.new_order(vehicle=Vehicle.objects.create(entity=w.a, customer=w.customer, plate="CE-1", make="Kia"),
                        complaint="Pneus", mileage=1000, bay=bay)
    with pytest.raises(ValidationError):
        run(other, "start", w.manager)


def test_rg12_missing_part_order_and_resume(w):
    rare = coded(product(w.a, "Courroie", price="30000", cost="20000"), "COUR")
    Operation.objects.filter(pk=w.oil.pk).update(parts=[{"product_code": "COUR", "quantity": 1},
                                                        {"product_code": "FLT", "quantity": 1}])
    j = job(w, Operation.objects.get(pk=w.oil.pk))
    assert s.add_catalogue_parts(j, w.manager, {}) == {"parts": 2, "requested": 1}
    o = run(w.order, "start", w.manager)
    o = run(o, "wait_parts", w.manager)
    with pytest.raises(ValidationError):
        run(o, "resume", w.manager)
    pr = PartRequest.objects.get(order=o)
    with pytest.raises(ValidationError):
        s.order_part(pr, w.manager, {})                            # supplier needed
    s.receive_part(pr, w.manager, {})
    assert RepairOrder.objects.get(pk=o.pk).status == "in_progress" and available(rare) == 1


def test_rg13_sublet_back_before_finish_with_margin(w):
    j = job(w, w.oil)
    sub = Sublet.objects.create(entity=w.a, order=w.order, supplier=contact(w.a, "Rectif Akwa"),
                                description="Rectification culasse", cost=D("40000"))
    o = run(w.order, "start", w.manager)
    s.clock_in(j, w.tech, {})
    s.clock_out(j, w.tech, {"finished": True})
    s.send_sublet(sub, w.manager, {})
    with pytest.raises(ValidationError):
        run(o, "finish", w.manager)
    assert s.return_sublet(sub, w.manager, {})["price"] == "46000"
    assert run(o, "finish", w.manager).total == D("54000.00")


# ── Finish, quality control, delivery, warranty ───────────────────────────────────────────────


def test_rg04_rg05_finish_issues_parts_and_plans_next_service(w):
    w.car.service_plan = ServicePlan.objects.get(entity=w.a, code="severe")
    w.car.save()
    part(w, w.filter, 1)
    work_done(w)
    w.car.refresh_from_db()
    assert available(w.filter) == 9
    assert w.car.mileage == 85000 and w.car.next_service_km == 90000 and w.car.mileage_on == TODAY


def test_rg14_quality_control_independent_and_failure(w):
    o = work_done(w)
    with pytest.raises(ValidationError):
        run(o, "deliver", w.manager)                               # no control yet
    with pytest.raises(ValidationError):
        s.quality_check(o, w.tech, {"passed": True})               # the technician cannot control his work
    s.quality_check(o, w.controller, {"passed": False, "notes": "Fuite au filtre"})
    o.refresh_from_db()
    assert o.status == "in_progress" and o.status_reason == "Fuite au filtre"
    o = run(o, "finish", w.manager)
    s.quality_check(o, w.controller, {"passed": True, "road_test_km": 5})
    assert run(o, "deliver", w.manager).status == "delivered"


def test_rg06_rg07_delivery_invoices_and_records_warranties(w):
    part(w, w.filter, 1)
    o = work_done(w)
    s.quality_check(o, w.controller, {"passed": True})
    o = run(o, "deliver", w.manager)
    assert o.invoice_id and o.delivered_at
    ws = Warranty.objects.filter(order=o)
    assert ws.count() == 2 and all(x.end == TODAY + dt.timedelta(days=90) for x in ws)
    assert s.vehicle_history(w.car)["warranties"]


def test_rg16_warranty_claim_free_order(w):
    part(w, w.filter, 1)
    o = work_done(w)
    s.quality_check(o, w.controller, {"passed": True})
    run(o, "deliver", w.manager)
    wa = Warranty.objects.get(order=o, line__kind="part")
    late = WarrantyClaim(entity=w.a, warranty=wa, date=wa.end + dt.timedelta(days=1), mileage=86000,
                         description="Fuite")
    with pytest.raises(ValidationError):
        s.validate_claim(late)
    c = WarrantyClaim(entity=w.a, warranty=wa, date=TODAY, mileage=86000, description="Fuite au filtre")
    s.validate_claim(c)
    c.save()
    c = claim_flow.run(c, "accept", actor=w.manager)
    free = c.order
    assert free.source == "warranty"
    part(w, w.filter, 1, order=free)
    assert s.recompute(free) == D("0")


# ── Courtesy vehicles ─────────────────────────────────────────────────────────────────────────


def test_rg15_courtesy_vehicle(w):
    cv = CourtesyVehicle.objects.create(entity=w.a, code="c1", name="Picanto", plate="LT-900-CV")
    loan = CourtesyLoan(entity=w.a, order=w.order, vehicle=cv, driver_licence="CE-2010-1",
                        out_at=timezone.now() - dt.timedelta(days=5), mileage_out=0)
    s.validate_loan(loan)
    loan.save()
    with pytest.raises(ValidationError):
        s.validate_loan(CourtesyLoan(entity=w.a, order=w.order, vehicle=cv, driver_licence="x",
                                     out_at=timezone.now(), mileage_out=0))
    o = work_done(w)
    s.quality_check(o, w.controller, {"passed": True})
    with pytest.raises(ValidationError):
        run(o, "deliver", w.manager)
    RepairOrder.objects.filter(pk=o.pk).update(status="in_progress")
    r = s.return_loan(loan, w.manager, {"mileage_back": 180, "fuel_back": 6})
    assert r == {"days": 5, "charged_days": 2}
    assert RepairLine.objects.filter(order=o, description__contains="2").exists()


# ── Reminders, recalls, bookings, interface ───────────────────────────────────────────────────


def test_rg17_service_reminders_once(w):
    Vehicle.objects.filter(pk=w.car.pk).update(next_service_date=TODAY + dt.timedelta(days=10))
    assert s.due_reminders(entity_id=w.a.pk) == 1
    assert s.due_reminders(entity_id=w.a.pk) == 0
    r = ServiceReminder.objects.get(vehicle=w.car)
    s.send_reminder(r, w.manager, {})
    assert ServiceReminder.objects.get(pk=r.pk).status == "sent"


def test_rg18_recall_matching(w):
    c = RecallCampaign.objects.create(entity=w.a, code="rc1", name="Airbag passager", make="toyota",
                                      model="Corolla", year_from=2015, year_to=2019, vin_prefix="JTD")
    RecallCampaign.objects.create(entity=w.a, code="rc2", name="Autre modèle", make="Toyota", model="Hilux")
    assert s.scan_recalls(c)["matched"] == 1
    assert s.checkin(w.order, w.manager, {"fuel_eighths": 3, "signed_by": "Jean Mbarga"})["recalls"] == [
        "Airbag passager"]


def test_rg19_booking_clash_and_arrival(w):
    bay = Bay.objects.get(entity=w.a, code="pont2")
    start = timezone.now() + dt.timedelta(days=1)
    b = Booking(entity=w.a, vehicle=w.car, start=start, hours=D("2"), bay=bay, request="Révision")
    s.validate_booking(b)
    b.save()
    with pytest.raises(ValidationError):
        s.validate_booking(Booking(entity=w.a, vehicle=w.car, start=start + dt.timedelta(hours=1), bay=bay,
                                   request="x"))
    b = booking_flow.run(b, "arrive", actor=w.manager, data={"mileage": 90000})
    assert b.order.source == "booking" and b.order.complaint == "Révision" and b.order.mileage_in == 90000
    assert s.workshop_load(entity_id=w.a.pk, day=start.date())["bays"] == []


def test_interface_open_repair_order_for_other_modules(w):
    o = s.open_repair_order(entity_id=w.a.pk, plate="lt 555 rv", complaint="Entretien flotte", mileage=12000,
                            owner=contact(w.a, "Agence de location"), make="Suzuki",
                            source_ref="vehicle_rental:7")
    assert o.vehicle.plate == "LT-555-RV" and o.source == "internal" and o.number
    assert s.open_repair_order(entity_id=w.a.pk, plate="LT-555-RV", complaint="Pneus").vehicle_id == o.vehicle_id


def test_r04_productivity(w):
    work_done(w)
    rows = s.productivity(entity_id=w.a.pk, start=TODAY, end=TODAY)
    assert rows and rows[0]["billed"] == "0.80"


# ── API, rights, isolation ────────────────────────────────────────────────────────────────────


def test_api_job_line_checkin_and_rights(w):
    r = w.api.post("/api/v1/garage/jobs", {"order_id": w.order.pk, "operation_id": w.oil.pk, "entity_id": w.a.pk},
                   format="json")
    assert r.status_code in (200, 201), r.content
    assert RepairLine.objects.filter(job_id=r.json()["id"]).exists()
    r = w.api.post(f"/api/v1/garage/orders/{w.order.pk}/checkin", {"fuel_eighths": 2, "damages": "Rayure aile AV"},
                   format="json")
    assert r.status_code == 200, r.content
    jid = Job.objects.filter(order=w.order).first().pk
    assert w.api_nobody.post(f"/api/v1/garage/jobs/{jid}/clock-in", {}, format="json").status_code == 403
    assert_isolated(w.api_b, "garage/orders", w.order.pk)
    schema = w.api.get(f"/api/v1/garage/_schema?entity={w.a.pk}").json()
    actions = {a["name"]: a for r in schema["resources"] for a in r["actions"]}
    assert not actions["clock-out"]["free"] and actions["clock-out"]["params"][0]["name"] == "finished"


def test_unknown_transition_refused(w):
    with pytest.raises(InvalidTransition):
        run(w.order, "deliver", w.manager)
    with pytest.raises(PermissionDenied):
        run(w.order, "start", UserFactory())
