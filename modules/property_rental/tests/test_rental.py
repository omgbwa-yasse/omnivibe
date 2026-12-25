"""Module 48: lease life cycle, rent calls (prorata, invoicing, receipts), deposit, API, isolation."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from modules.property_rental import services as s
from modules.property_rental.models import Inspection, Lease, Property, PropertyType, RentCall
from modules.property_rental.workflows import lease_flow
from omni.core.errors import InvalidTransition
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


def api_for(user) -> APIClient:
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    from omni.vertical_testing import module_perms

    w = world("property_rental")
    from omni.core.models import Grant, Position

    pos = Position.objects.get(title="Responsable", unit=w.unit)
    for p in ("sales.view", "sales.manage", "sales.operate"):
        Grant.objects.create(position=pos, permission=p)
    assert module_perms("property_rental")
    apt = PropertyType.objects.get(entity=w.a, code="apartment")
    w.flat = Property.objects.create(entity=w.a, code="A1", name="Appartement A1", type=apt)
    w.tenant = contact(w.a, "Marie Essomba", kind="person")
    w.lease = Lease.objects.create(
        entity=w.a,
        property=w.flat,
        tenant=w.tenant,
        start_date=dt.date(2026, 3, 16),
        rent=Decimal("100000"),
        charges=Decimal("10000"),
        deposit=Decimal("200000"),
    )
    w.api, w.api_b, w.api_nobody = api_for(w.manager), api_for(w.outsider), api_for(w.nobody)
    return w


def activate(w):
    Inspection.objects.create(entity=w.a, lease=w.lease, kind="entry", date=w.lease.start_date, signed_by_tenant=True)
    return lease_flow.run(w.lease, "activate", actor=w.manager)


def test_contract_and_defaults(w):
    assert_contract("property_rental")
    assert_defaults_idempotent("property_rental", w.a)


def test_rg09_activation_needs_signed_checkin_then_property_is_let(w):
    with pytest.raises(Exception, match="RG09"):
        lease_flow.run(w.lease, "activate", actor=w.manager)
    lease = activate(w)
    assert lease.status == "active" and Property.objects.get(pk=w.flat.pk).status == "let"


def test_rg01_one_running_lease_per_property(w):
    activate(w)
    other = Lease.objects.create(
        entity=w.a,
        property=w.flat,
        tenant=contact(w.a, "Paul", kind="person"),
        start_date=dt.date(2026, 4, 1),
        rent=Decimal("1"),
    )
    Inspection.objects.create(entity=w.a, lease=other, kind="entry", date=other.start_date, signed_by_tenant=True)
    with pytest.raises(Exception, match="RG01"):
        lease_flow.run(other, "activate", actor=w.manager)


def test_rg08_deposit_cap(w):
    w.lease.deposit = Decimal("400000")
    with pytest.raises(Exception, match="RG08"):
        s.validate_lease(w.lease)


def test_rg02_rg03_rg04_prorated_first_call_invoiced_and_idempotent(w):
    activate(w)
    call = s.issue_rent_call(w.lease, on=dt.date(2026, 3, 20), actor=w.manager)
    # 16 → 31 March = 16 of 31 days
    assert call.rent == Decimal("51612.90") and call.charges == Decimal("5161.29")
    assert call.invoice is not None and call.invoice.total == call.total
    assert s.issue_rent_call(w.lease, on=dt.date(2026, 3, 25), actor=w.manager).pk == call.pk
    april = s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)
    assert april.total == Decimal("110000.00") and april.due_date == dt.date(2026, 4, 5)


def test_rg05_partial_payment_no_receipt_full_payment_receipt(w):
    activate(w)
    call = s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)
    call = s.pay_rent(call, w.manager, {"amount": "60000"})
    assert call.status == "partial" and call.receipt_number == ""
    call = s.pay_rent(call, w.manager, {})
    assert call.status == "paid" and call.receipt_number.startswith("QUIT-")
    call.invoice.refresh_from_db()
    assert call.invoice.state == "paid"


def test_arrears_report(w):
    activate(w)
    s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)
    rows = s.arrears(entity_id=w.a.pk, on=dt.date(2026, 4, 20))
    assert rows[0]["days_late"] == 15 and rows[0]["balance"] == Decimal("110000.00")


def test_rg06_indexation_once_a_year(w):
    w.lease.indexation_rate = Decimal("2.5")
    w.lease.save()
    activate(w)
    with pytest.raises(Exception, match="RG06"):
        s.index_rent(w.lease, w.manager, {"on": "2026-12-01"})
    lease = s.index_rent(Lease.objects.get(pk=w.lease.pk), w.manager, {"on": "2027-03-16"})
    assert lease.rent == Decimal("102500.00")


def test_rg07_notice_and_end_with_deposit_offsetting_arrears(w):
    activate(w)
    s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)  # 110 000 unpaid
    lease = lease_flow.run(w.lease, "give_notice", actor=w.manager, data={"reason": "Mutation"})
    assert lease.end_date and lease.status == "notice"
    with pytest.raises(Exception, match="RG07"):
        lease_flow.run(lease, "end", actor=w.manager)
    Inspection.objects.create(entity=w.a, lease=lease, kind="exit", date=dt.date(2026, 7, 1))
    lease = lease_flow.run(lease, "end", actor=w.manager, data={"deductions": "20000"})
    assert lease.deposit_refunded == Decimal("70000") and lease.deposit_deductions == Decimal("130000")
    assert Property.objects.get(pk=w.flat.pk).status == "available"
    with pytest.raises(InvalidTransition):
        lease_flow.run(lease, "activate", actor=w.manager)


def test_api_rights_numbering_and_isolation(w):
    r = w.api.post(
        "/api/v1/property_rental/leases",
        {
            "entity_id": w.a.pk,
            "property_id": w.flat.pk,
            "tenant_id": str(w.tenant.pk),
            "start_date": "2026-05-01",
            "rent": "50000",
            "deposit": "50000",
        },
        format="json",
    )
    assert r.status_code == 201, r.json()
    assert r.json()["number"].startswith("BAIL-2026-")
    assert (
        w.api.post(
            "/api/v1/property_rental/leases",
            {
                "entity_id": w.a.pk,
                "property_id": w.flat.pk,
                "tenant_id": str(w.tenant.pk),
                "start_date": "2026-05-01",
                "rent": "50000",
                "deposit": "500000",
            },
            format="json",
        ).status_code
        == 422
    )  # RG08
    pk = r.json()["id"]
    assert w.api_nobody.get("/api/v1/property_rental/leases").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/property_rental/leases/{pk}").status_code == 404
    assert w.api.post(f"/api/v1/property_rental/leases/{pk}/activate", {}, format="json").status_code == 422
    assert RentCall.objects.count() == 0


# ── v0.2 ─────────────────────────────────────────────────────────────────────────────────────

from modules.property_rental.models import (  # noqa: E402
    ChargeExpense,
    ChargeType,
    DepositDeduction,
    Equipment,
    Guarantee,
    Incident,
    IndexSeries,
    IndexValue,
    InspectionItem,
    ManagementMandate,
    OwnerStatement,
    Reminder,
    RentRevision,
    TenantPayment,
)
from modules.property_rental.workflows import incident_flow, statement_flow  # noqa: E402
from omni.core.settings import set_setting  # noqa: E402
from omni.testing import UserFactory  # noqa: E402

D = Decimal


def param(w, key, value):
    set_setting("property_rental", key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def test_rg05_payment_allocated_oldest_first_and_credit_used_later(w):
    activate(w)
    april = s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)
    may = s.issue_rent_call(w.lease, on=dt.date(2026, 5, 2), actor=w.manager)
    pay = s.receive_payment(w.lease, w.manager, {"amount": "250000", "method": "mobile", "date": "2026-05-06"})
    assert pay.number.startswith("ENC-") and pay.allocated == D("220000") and pay.unallocated == D("30000")
    april.refresh_from_db()
    may.refresh_from_db()
    assert april.status == may.status == "paid" and april.receipt_number and may.receipt_number
    june = s.issue_rent_call(w.lease, on=dt.date(2026, 6, 2), actor=w.manager)
    june.refresh_from_db()
    assert june.amount_paid == D("30000") and june.status == "partial"
    assert TenantPayment.objects.get(pk=pay.pk).unallocated == 0


def test_rg10_graduated_reminders_once_per_level_with_fee(w):
    activate(w)
    ReminderLevel = s.ReminderLevel
    ReminderLevel.objects.filter(entity=w.a, code="R2").update(fee=D("2000"))
    call = s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)  # due 5 April
    assert s.send_reminders(entity_id=w.a.pk, on=dt.date(2026, 4, 12), actor=w.manager) == 1  # R1
    assert s.send_reminders(entity_id=w.a.pk, on=dt.date(2026, 4, 13), actor=w.manager) == 0
    assert s.send_reminders(entity_id=w.a.pk, on=dt.date(2026, 4, 21), actor=w.manager) == 1  # R2 + fee
    r2 = Reminder.objects.get(call=call, level__code="R2")
    assert r2.fee_call.total == D("2000") and r2.fee_call.kind == "fee"
    assert s.arrears(entity_id=w.a.pk, on=dt.date(2026, 4, 22))[0]["reminder"] == "R2"


def test_rg09_inspection_comparison_and_motivated_deductions(w):
    lease = activate(w)
    entry = lease.inspections.get(kind="entry")
    InspectionItem.objects.create(entity=w.a, inspection=entry, room="Salon", element="Murs", state="good")
    InspectionItem.objects.create(entity=w.a, inspection=entry, room="Cuisine", element="Évier", state="new")
    lease = lease_flow.run(lease, "give_notice", actor=w.manager, data={"reason": "Départ", "on": "2026-04-01"})
    exit_ = Inspection.objects.create(entity=w.a, lease=lease, kind="exit", date=dt.date(2026, 7, 1))
    assert s.copy_entry_items(exit_, w.manager, {}) == 2
    exit_.items.filter(element="Murs").update(state="poor", notes="Trous")
    degraded = s.compare_inspections(lease)
    assert [d["element"] for d in degraded] == ["Murs"]
    assert s.deduct_degradations(lease, w.manager, {"amounts": {str(degraded[0]["item_id"]): "45000"}}) == 1
    with pytest.raises(Exception, match="RG08"):
        lease_flow.run(lease, "end", actor=w.manager, data={"deductions": "10000"})  # P12: reason required
    lease = lease_flow.run(lease, "end", actor=w.manager, data={"offset_arrears": False})
    assert lease.deposit_deductions == D("45000") and lease.deposit_refunded == D("155000")
    assert DepositDeduction.objects.filter(lease=lease).count() == 1
    lease = s.refund_deposit(lease, w.manager, {"on": "2026-07-10"})
    assert lease.deposit_refunded_on == dt.date(2026, 7, 10)
    with pytest.raises(Exception, match="RG08"):
        s.refund_deposit(lease, w.manager, {})


def test_rg06_revision_by_index_and_cap(w):
    series = IndexSeries.objects.get(entity=w.a, code="national")
    IndexValue.objects.create(entity=w.a, series=series, period=dt.date(2026, 1, 1), value=D("100"))
    IndexValue.objects.create(entity=w.a, series=series, period=dt.date(2027, 1, 1), value=D("104"))
    w.lease.index_series = series
    s.validate_lease(w.lease)
    w.lease.save()
    assert w.lease.index_base == D("100")
    activate(w)
    lease = s.index_rent(Lease.objects.get(pk=w.lease.pk), w.manager, {"on": "2027-03-16"})
    assert lease.rent == D("104000.00") and lease.index_base == D("104")
    IndexValue.objects.create(entity=w.a, series=series, period=dt.date(2028, 1, 1), value=D("120"))
    param(w, "revision.cap_percent", "5")
    lease = s.index_rent(lease, w.manager, {"on": "2028-03-16"})
    assert lease.rent == D("109200.00") and RentRevision.objects.filter(lease=lease, capped=True).count() == 1


def test_rg11_settlement_with_building_share_and_credit(w):
    building = Property.objects.create(
        entity=w.a, code="IMM", name="Immeuble", type=PropertyType.objects.get(entity=w.a, code="building")
    )
    apt = PropertyType.objects.get(entity=w.a, code="apartment")
    Property.objects.filter(pk=w.flat.pk).update(parent=building, surface=D("60"))
    Property.objects.create(entity=w.a, code="A2", name="A2", type=apt, parent=building, surface=D("40"))
    w.lease = Lease.objects.get(pk=w.lease.pk)
    w.lease.start_date = dt.date(2026, 1, 1)
    w.lease.save()
    activate(w)
    for month in range(1, 13):
        s.issue_rent_call(w.lease, on=dt.date(2026, month, 2), actor=w.manager)  # 12 × 10 000 provisions
    water = ChargeType.objects.get(entity=w.a, code="water")
    tax = ChargeType.objects.get(entity=w.a, code="property_tax")
    ChargeExpense.objects.create(
        entity=w.a, property=building, type=water, date=dt.date(2026, 6, 1), amount=D("300000")
    )
    ChargeExpense.objects.create(entity=w.a, property=building, type=tax, date=dt.date(2026, 6, 1), amount=D("500000"))
    r = s.compute_settlement(w.lease, 2026)
    assert r["provisions"] == D("120000.00") and r["actual"] == D("180000.00")  # 60 % of water only
    st = s.settle_charges(w.lease, w.manager, {"year": 2026})
    assert st.balance == D("60000.00") and st.call.total == D("60000.00") and st.call.kind == "settlement"
    with pytest.raises(Exception, match="RG11"):
        s.settle_charges(w.lease, w.manager, {"year": 2026})


def test_rg12_rg13_owner_statement(w):
    owner = contact(w.a, "M. Fouda", kind="person")
    m = ManagementMandate(entity=w.a, owner=owner, start_date=dt.date(2026, 1, 1), fee_rate=D("8"))
    s.validate_mandate(m)
    m.save()
    assert m.number.startswith("MG-")
    flat = Property.objects.get(pk=w.flat.pk)
    flat.mandate = m
    s.validate_property(flat)
    flat.save()
    assert flat.owner_id == owner.pk
    activate(w)
    call = s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)
    s.pay_rent(call, w.manager, {"date": "2026-04-05"})
    inc = Incident.objects.create(entity=w.a, property=flat, title="Fuite", cost=D("15000"))
    incident_flow.run(inc, "close", actor=w.manager, data={"on": "2026-04-20"})
    st = s.build_statement(m, w.manager, {"month": "2026-04-01"})
    assert st.collected == D("110000.00") and st.fees == D("8000.00")  # 8 % of the rent part
    assert st.expenses == D("15000") and st.net == D("87000.00") and st.lines.count() == 3
    st = statement_flow.run(st, "validate", actor=w.manager)
    assert st.number.startswith("RG-")
    with pytest.raises(Exception, match="RG13"):
        s.build_statement(m, w.manager, {"month": "2026-04-15"})
    st = statement_flow.run(st, "pay", actor=w.manager, data={"reference": "VIR-1"})
    assert st.status == "paid" and OwnerStatement.objects.get(pk=st.pk).payment_reference == "VIR-1"


def test_rg15_warranty_and_tenant_repair(w):
    activate(w)
    flat = Property.objects.get(pk=w.flat.pk)
    heater = Equipment.objects.create(
        entity=w.a, property=flat, name="Chauffe-eau", warranty_until=dt.date.today() + dt.timedelta(days=30)
    )
    inc = Incident(
        entity=w.a, property=flat, lease=w.lease, equipment=heater, title="Panne", charged_to="tenant", cost=D("20000")
    )
    s.validate_incident(inc)
    inc.save()
    assert inc.under_warranty
    incident_flow.run(inc, "close", actor=w.manager)
    assert not RentCall.objects.filter(kind="fee").exists()
    inc2 = Incident(entity=w.a, property=flat, lease=w.lease, title="Vitre cassée", charged_to="tenant", cost=D("8000"))
    s.validate_incident(inc2)
    inc2.save()
    incident_flow.run(inc2, "close", actor=w.manager)
    assert RentCall.objects.get(kind="fee").total == D("8000")


def test_rg14_guarantee_and_deposit_call(w):
    param(w, "guarantee.required", True)
    param(w, "deposit.call_on_activation", True)
    Inspection.objects.create(entity=w.a, lease=w.lease, kind="entry", date=w.lease.start_date, signed_by_tenant=True)
    with pytest.raises(Exception, match="RG14"):
        lease_flow.run(w.lease, "activate", actor=w.manager)
    Guarantee.objects.create(entity=w.a, lease=w.lease, kind="bank", reference="GAR-1", amount=D("300000"))
    lease = lease_flow.run(w.lease, "activate", actor=w.manager)
    deposit = RentCall.objects.get(lease=lease, kind="deposit")
    s.issue_rent_call(lease, on=dt.date(2026, 4, 2), actor=w.manager)
    s.receive_payment(lease, w.manager, {"amount": "200000"})  # deposit first
    deposit.refresh_from_db()
    assert deposit.status == "paid" and Lease.objects.get(pk=lease.pk).deposit_received == D("200000")


def test_daily_and_reports(w):
    activate(w)
    out = s.daily(entity_id=w.a.pk, on=dt.date(2026, 4, 1), actor=w.manager)
    assert out["calls"] == 1
    assert s.daily(entity_id=w.a.pk, on=dt.date(2026, 4, 12), actor=w.manager)["reminders"] == 1
    roll = s.rent_roll(entity_id=w.a.pk)
    assert roll[0]["tenant"] == "Marie Essomba" and roll[0]["balance"] == D("110000.00")
    assert s.deposits_held(entity_id=w.a.pk)["held"] == D("200000")


def test_api_v02_payments_and_rights(w):
    activate(w)
    s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)
    r = w.api.post(f"/api/v1/property_rental/leases/{w.lease.pk}/receive_payment", {"amount": "50000"}, format="json")
    assert r.status_code == 200, r.json()
    assert w.api.get("/api/v1/property_rental/payments").json()["total"] == 1
    assert w.api.get("/api/v1/property_rental/allocations").json()["total"] == 1
    assert w.api_b.get("/api/v1/property_rental/payments").json()["total"] == 0
    assert w.api_nobody.post(
        f"/api/v1/property_rental/leases/{w.lease.pk}/receive_payment", {"amount": "1"}, format="json"
    ).status_code in (403, 404)
    lease = w.api.get(f"/api/v1/property_rental/leases/{w.lease.pk}").json()
    assert lease["arrears"] == "60000.00"
