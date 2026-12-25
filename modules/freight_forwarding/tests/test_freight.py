"""Module 65 v0.2: ISO 6346, documents by regime, duties and advances, release, free time (demurrage, detention,
storage), quotations, chargeable weight, Incoterms, haulage with POD, subcontracting, invoicing, claims."""

import datetime as dt
from decimal import Decimal

import pytest

from modules.freight_forwarding import defaults
from modules.freight_forwarding import services as s
from modules.freight_forwarding.models import (
    Advance,
    CargoClaim,
    Carrier,
    Charge,
    Container,
    CustomsRegime,
    Declaration,
    DeclarationLine,
    DocumentType,
    FreeTimeRule,
    Haulage,
    HsCode,
    Package,
    Quotation,
    QuotationLine,
    Shipment,
    ShipmentDocument,
    Subcontract,
    Terminal,
)
from modules.freight_forwarding.workflows import (
    claim_flow,
    declaration_flow,
    haulage_flow,
    quotation_flow,
    shipment_flow,
    subcontract_flow,
)
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

D = Decimal


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("freight_forwarding")
    defaults.install(w.a)
    w.customer = contact(w.a, "Import SARL")
    w.ship = Shipment.objects.create(
        entity=w.a,
        customer=w.customer,
        origin="Shanghai",
        destination="Douala",
        number="TR-1",
        goods_value=D("10000000"),
    )
    return w


def _declared_paid(w, total_value="1000000"):
    decl = Declaration.objects.create(entity=w.a, shipment=w.ship)
    DeclarationLine.objects.create(
        entity=w.a,
        declaration=decl,
        hs_code="85171300",
        description="Téléphones",
        customs_value=D(total_value),
        duty_rate=D("10"),
        vat_rate=D("19.25"),
        other_taxes_rate=D("2"),
    )
    return decl


def test_contract_defaults(w):
    assert_contract("freight_forwarding")
    assert_defaults_idempotent("freight_forwarding", w.a)
    assert CustomsRegime.objects.get(entity=w.a, code="IM4").required_documents.count() == 4


@pytest.mark.parametrize(
    "number,ok", [("CSQU3054383", True), ("MSKU1234565", True), ("CSQU3054384", False), ("CSQ3054383", False)]
)
def test_rg01_iso6346(number, ok):
    assert s.iso6346_valid(number) is ok


def test_rg02_rg03_duties_release_and_rg05_invoice(w):
    decl = _declared_paid(w)
    for step in ("documents", "declare"):
        shipment_flow.run(w.ship, step, actor=w.manager)
    with pytest.raises(Exception, match="RG03"):
        shipment_flow.run(w.ship, "release", actor=w.manager)
    decl = declaration_flow.run(decl, "lodge", actor=w.manager, data={"customs_reference": "C-123"})
    assert (decl.duties, decl.taxes) == (D("100000.00"), D("235600.00"))  # 20 000 + 19.25 % × 1 120 000
    declaration_flow.run(decl, "assess", actor=w.manager)
    declaration_flow.run(decl, "pay", actor=w.manager, data={"receipt": "Q-9"})
    shipment_flow.run(w.ship, "release", actor=w.manager)
    shipment_flow.run(w.ship, "deliver", actor=w.manager)
    Charge.objects.create(
        entity=w.a, shipment=w.ship, kind="service", label="Honoraires", amount=D("100000"), cost=D("20000")
    )
    ship = shipment_flow.run(w.ship, "close", actor=w.manager)
    assert ship.invoice.total == D("335600.00") + D("119250.00")
    assert [e["event"] for e in s.tracking(ship)["events"]] == [
        "documents_received",
        "declared",
        "released",
        "delivered",
    ]
    assert s.margin(ship)["margin"] == "80000"


def test_rg07_regime_documents_block_declaration(w):
    w.ship.regime = CustomsRegime.objects.get(entity=w.a, code="IM4")
    w.ship.save()
    shipment_flow.run(w.ship, "documents", actor=w.manager)
    assert ShipmentDocument.objects.filter(shipment=w.ship).count() == 4
    with pytest.raises(Exception, match="RG07"):
        shipment_flow.run(w.ship, "declare", actor=w.manager)
    ShipmentDocument.objects.filter(shipment=w.ship).update(state="received")
    shipment_flow.run(w.ship, "declare", actor=w.manager)


def test_rg02_hs_reference_fills_rates(w):
    hs = HsCode.objects.create(
        entity=w.a, code="85171300", description="Téléphones", duty_rate=D("5"), vat_rate=D("19.25")
    )
    decl = Declaration.objects.create(entity=w.a, shipment=w.ship)
    ln = DeclarationLine(entity=w.a, declaration=decl, hs=hs, customs_value=D("100"))
    s.validate_line(ln)
    assert (ln.hs_code, ln.duty_rate) == ("85171300", D("5"))
    with pytest.raises(Exception, match="RG02"):
        s.validate_line(DeclarationLine(entity=w.a, declaration=decl, hs_code="12A", description="x"))


def test_rg13_advance_must_cover_duties(w, monkeypatch):
    real = s._p
    monkeypatch.setattr(s, "_p", lambda key, e: True if key == "advance.required" else real(key, e))
    decl = _declared_paid(w)
    for step in ("lodge", "assess"):
        decl = declaration_flow.run(decl, step, actor=w.manager)
    with pytest.raises(Exception, match="RG13"):
        declaration_flow.run(decl, "pay", actor=w.manager)
    Advance.objects.create(entity=w.a, shipment=w.ship, received_on=dt.date.today(), amount=D("400000"))
    declaration_flow.run(decl, "pay", actor=w.manager, data={"receipt": "Q"})
    assert s.balance(w.ship)["available"] == D("400000") - D("335600.00")


def test_rg04_demurrage_default_and_tiered(w):
    c = Container(
        entity=w.a,
        shipment=w.ship,
        number="CSQU3054383",
        type="20DV",
        free_days=10,
        discharged_on=dt.date(2026, 1, 1),
        returned_on=dt.date(2026, 1, 15),
    )
    s.validate_container(c)
    c.save()
    assert s.demurrage(c) == {"days": 4, "amount": D("60000")}
    with pytest.raises(Exception, match="RG01"):
        s.validate_container(Container(entity=w.a, shipment=w.ship, number="ABCD1234567"))
    line = Carrier.objects.create(entity=w.a, code="MSK", name="Ligne A")
    FreeTimeRule.objects.create(
        entity=w.a,
        carrier=line,
        kind="demurrage",
        size="40",
        free_days=7,
        rate=D("10000"),
        tier_days=5,
        rate_after=D("20000"),
    )
    w.ship.carrier_ref = line
    w.ship.save()
    c2 = Container(
        entity=w.a,
        shipment=w.ship,
        number="MSKU1234565",
        type="40HC",
        discharged_on=dt.date(2026, 1, 1),
        gate_out_on=dt.date(2026, 1, 16),
    )
    s.validate_container(c2)
    c2.save()
    assert c2.free_days == 7
    assert s.demurrage(c2) == {"days": 8, "amount": D("110000")}  # 5 × 10 000 + 3 × 20 000


def test_rg11_rg12_storage_and_detention(w):
    line = Carrier.objects.create(entity=w.a, code="L", name="Ligne")
    FreeTimeRule.objects.create(
        entity=w.a, carrier=line, kind="detention", size="20", free_days=5, rate=D("8000"), tier_days=30
    )
    w.ship.carrier_ref = line
    w.ship.terminal = Terminal.objects.create(
        entity=w.a,
        code="T",
        name="Terminal",
        storage_free_days=7,
        storage_rate_20=D("5000"),
        storage_rate_40=D("10000"),
    )
    w.ship.save()
    c = Container.objects.create(
        entity=w.a,
        shipment=w.ship,
        number="CSQU3054383",
        type="20DV",
        discharged_on=dt.date(2026, 1, 1),
        gate_out_on=dt.date(2026, 1, 10),
        returned_on=dt.date(2026, 1, 20),
    )
    assert s.storage(c) == {"days": 2, "amount": D("10000")}
    assert s.detention(c) == {"days": 5, "amount": D("40000")}


def test_rg17_free_time_alert(w):
    today = dt.date.today()
    Container.objects.create(
        entity=w.a,
        shipment=w.ship,
        number="CSQU3054383",
        type="20DV",
        free_days=10,
        discharged_on=today - dt.timedelta(days=9),
    )
    alerts = s.free_time_alerts(w.a.pk)
    assert len(alerts) == 1 and alerts[0]["days_left"] == 1
    assert s.daily()["alerts"] >= 1


def test_rg10_quotation_opens_file(w):
    q = Quotation.objects.create(
        entity=w.a, number="COT-1", customer=w.customer, origin="Shanghai", destination="Douala", incoterm="FOB"
    )
    QuotationLine.objects.create(
        entity=w.a, quotation=q, kind="freight", label="Fret maritime", cost=D("800000"), amount=D("900000")
    )
    QuotationLine.objects.create(entity=w.a, quotation=q, kind="service", label="Transit", amount=D("150000"))
    with pytest.raises(Exception, match="RG09"):  # under CIF the seller pays the freight
        s.validate_quote_line(
            QuotationLine(
                entity=w.a, quotation=Quotation(entity=w.a, incoterm="CIF", direction="import"), kind="freight"
            )
        )
    q = quotation_flow.run(q, "send", actor=w.manager)
    assert q.total == D("1050000") and q.valid_until
    q = quotation_flow.run(q, "accept", actor=w.manager)
    assert q.shipment.number and q.shipment.charges.filter(estimated=True).count() == 2


def test_rg08_chargeable_weight(w):
    w.ship.mode = "air"
    w.ship.save()
    Package.objects.create(entity=w.a, shipment=w.ship, count=2, gross_weight_kg=D("100"), volume_m3=D("1.2"))
    w.ship.refresh_from_db()
    assert w.ship.chargeable_weight == D("200.40")  # 1.2 m³ × 167


def test_rg15_haulage_pod_and_rg14_subcontract(w):
    w.ship.status = "released"
    w.ship.save()
    c = Container.objects.create(
        entity=w.a, shipment=w.ship, number="CSQU3054383", type="20DV", discharged_on=dt.date.today()
    )
    h = Haulage.objects.create(
        entity=w.a,
        shipment=w.ship,
        container=c,
        delivery_address="Zone Bassa",
        planned_on=dt.date.today(),
        cost=D("120000"),
    )
    h = haulage_flow.run(h, "depart", actor=w.manager)
    c.refresh_from_db()
    assert c.gate_out_on == dt.date.today()
    with pytest.raises(Exception, match="RG15"):
        haulage_flow.run(h, "deliver", actor=w.manager)
    haulage_flow.run(h, "deliver", actor=w.manager, data={"received_by": "M. Ndi"})
    assert Charge.objects.filter(shipment=w.ship, kind="service", amount=D("120000")).exists()
    sc = Subcontract.objects.create(
        entity=w.a,
        shipment=w.ship,
        supplier=contact(w.a, "Manut SA"),
        service="Manutention",
        cost=D("50000"),
        rebill_as="disbursement",
    )
    with pytest.raises(Exception, match="RG14"):
        subcontract_flow.run(sc, "done", actor=w.manager)
    subcontract_flow.run(sc, "done", actor=w.manager, data={"supplier_invoice": "F-77"})
    assert Charge.objects.get(shipment=w.ship, label="Manutention").receipt == "F-77"


def test_rg16_claim(w):
    w.ship.status = "delivered"
    w.ship.save()
    cl = CargoClaim.objects.create(
        entity=w.a, shipment=w.ship, found_on=dt.date.today(), description="Cartons", amount_claimed=D("300000")
    )
    cl = claim_flow.run(cl, "file", actor=w.manager)
    with pytest.raises(Exception, match="RG16"):
        claim_flow.run(cl, "settle", actor=w.manager, data={"amount_settled": "400000"})
    cl = claim_flow.run(cl, "settle", actor=w.manager, data={"amount_settled": "250000"})
    assert cl.amount_settled == D("250000")


def test_rg09_incoterm_sea_only(w):
    w.ship.mode, w.ship.incoterm = "air", "FOB"
    with pytest.raises(Exception, match="RG09"):
        s.validate_shipment(w.ship)
    assert s.incoterm_split("CIF", w.a.pk) == {"freight": "seller", "insurance": "seller"}
    assert DocumentType.objects.filter(entity=w.a).count() == 9


def test_api_isolation(w):
    assert w.api.get("/api/v1/freight_forwarding/shipments").json()["total"] == 1
    assert w.api_nobody.get("/api/v1/freight_forwarding/shipments").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/freight_forwarding/shipments/{w.ship.pk}").status_code == 404
    assert w.api.get("/api/v1/freight_forwarding/incoterms").json()["total"] == 11
