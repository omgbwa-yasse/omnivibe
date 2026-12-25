"""Rules of module 65 v0.2 (RG01–RG18). docs/02-fonctionnalites.md."""

from __future__ import annotations

import datetime as dt
import re
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Count, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import bill, emit, payload, require

from .models import (
    Advance,
    CargoClaim,
    Charge,
    Container,
    Declaration,
    DeclarationLine,
    FreeTimeRule,
    Haulage,
    Incoterm,
    Package,
    Quotation,
    QuotationLine,
    Shipment,
    ShipmentDocument,
    Subcontract,
    TrackingEvent,
)

M = "freight_forwarding"
CENT = Decimal("0.01")
ZERO = Decimal("0")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _today():
    return timezone.localdate()


def _event(s: Shipment, code: str, actor, location: str = "", note: str = "", visible: bool = True) -> None:
    TrackingEvent.objects.create(
        entity_id=s.entity_id,
        shipment=s,
        date=timezone.now(),
        code=code,
        location=location,
        note=note,
        visible_to_customer=visible,
        created_by=actor,
    )


# ── RG01 ISO 6346 ─────────────────────────────────────────────────────────────────────────────


def iso6346_valid(number: str) -> bool:
    """RG01 ISO 6346: 3-letter owner code, category letter (U, J, Z), 6 digits, check digit."""
    number = (number or "").upper().replace(" ", "")
    if not re.fullmatch(r"[A-Z]{3}[UJZ]\d{7}", number):
        return False
    values, v = {}, 10
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if v % 11 == 0:
            v += 1
        values[letter] = v
        v += 1
    total = sum((values[c] if c.isalpha() else int(c)) * 2**i for i, c in enumerate(number[:10]))
    return total % 11 % 10 == int(number[10])


def validate_container(c: Container) -> None:
    c.number = c.number.upper().replace(" ", "")
    require(iso6346_valid(c.number), "RG01", _("Invalid container number (ISO 6346 check digit)."), "number")
    require(
        c.shipment.mode == "sea" or c.shipment.mode == "rail",
        "RG01",
        _("Containers belong to sea or rail files."),
        "shipment",
    )
    for a, b, f in (
        ("discharged_on", "gate_out_on", "gate_out_on"),
        ("gate_out_on", "returned_on", "returned_on"),
        ("discharged_on", "returned_on", "returned_on"),
    ):
        x, y = getattr(c, a), getattr(c, b)
        require(not (x and y) or y >= x, "RG04", _("The container dates are not in order."), f)
    if c.pk is None and c.shipment.carrier_ref_id:
        rule = FreeTimeRule.objects.filter(carrier_id=c.shipment.carrier_ref_id, kind="demurrage", size=c.size).first()
        if rule:
            c.free_days = rule.free_days


# ── RG02 HS codes and duties ──────────────────────────────────────────────────────────────────


def validate_line(line: DeclarationLine) -> None:
    if line.hs_id:
        hs = line.hs
        line.hs_code = line.hs_code or hs.code
        line.description = line.description or hs.description
        if line.pk is None and not (line.duty_rate or line.vat_rate or line.other_taxes_rate):
            line.duty_rate, line.vat_rate, line.other_taxes_rate = hs.duty_rate, hs.vat_rate, hs.other_taxes_rate
    require(
        re.fullmatch(r"\d{6,10}", line.hs_code or "") is not None,
        "RG02",
        _("The HS code has 6 to 10 digits."),
        "hs_code",
    )
    require(line.declaration.status == "draft", "RG02", _("The declaration is lodged."))


def assess(decl: Declaration) -> None:
    """RG02 duty = value × duty %; other taxes = value × rate; VAT = (value + duty + other) × VAT %."""
    duties = taxes = ZERO
    for ln in decl.lines.all():
        duty = (ln.customs_value * ln.duty_rate / 100).quantize(CENT, ROUND_HALF_UP)
        other = (ln.customs_value * ln.other_taxes_rate / 100).quantize(CENT, ROUND_HALF_UP)
        vat = ((ln.customs_value + duty + other) * ln.vat_rate / 100).quantize(CENT, ROUND_HALF_UP)
        duties, taxes = duties + duty, taxes + other + vat
    decl.duties, decl.taxes, decl.total = duties, taxes, duties + taxes


def guard_lodge(decl: Declaration, actor, data) -> None:
    require(decl.lines.exists(), "RG02", _("The declaration has no line."))
    assess(decl)
    decl.customs_reference = data.get("customs_reference", decl.customs_reference)


def guard_pay(decl: Declaration, actor, data) -> None:
    """RG13 with P07, duties are paid only when the customer's advances cover them."""
    if _p("advance.required", decl.entity_id):
        bal = balance(decl.shipment)
        require(
            bal["available"] >= decl.total,
            "RG13",
            _("Customer advances (%(a)s) do not cover the duties (%(t)s).") % {"a": bal["available"], "t": decl.total},
        )


def effect_pay(decl: Declaration, actor, data) -> None:
    """RG03 duties paid by the forwarder become a disbursement re-billed to the customer."""
    decl.receipt = data.get("receipt", "")
    Charge.objects.create(
        entity_id=decl.entity_id,
        shipment_id=decl.shipment_id,
        kind="disbursement",
        label=_("Customs duties and taxes %(r)s") % {"r": decl.customs_reference},
        amount=decl.total,
        cost=decl.total,
        receipt=decl.receipt,
        created_by=actor,
    )


# ── RG07 documents and RG03 release ───────────────────────────────────────────────────────────


def missing_documents(s: Shipment) -> list[str]:
    """RG07 documents the customs regime requires that are not received yet."""
    if not s.regime_id:
        return []
    have = set(s.documents.filter(state__in=("received", "checked")).values_list("doc_type_id", flat=True))
    return [d.name for d in s.regime.required_documents.all() if d.pk not in have]


def effect_regime_documents(s: Shipment) -> int:
    """Expected document rows from the regime's list (idempotent)."""
    if not s.regime_id:
        return 0
    n = 0
    for d in s.regime.required_documents.all():
        n += ShipmentDocument.objects.get_or_create(entity_id=s.entity_id, shipment=s, doc_type=d)[1]
    return n


def guard_documents(s: Shipment, actor, data) -> None:
    effect_regime_documents(s)


def guard_declare(s: Shipment, actor, data) -> None:
    missing = missing_documents(s)
    require(not missing, "RG07", _("Missing documents: %(d)s.") % {"d": ", ".join(missing)})


def validate_document(d: ShipmentDocument) -> None:
    if d.state != "expected" and not d.received_on:
        d.received_on = _today()


def guard_release(s: Shipment, actor, data) -> None:
    """RG03 release only when every declaration is paid."""
    require(
        s.declarations.exists() and not s.declarations.exclude(status="paid").exists(),
        "RG03",
        _("Customs duties are not all paid."),
    )


# ── RG08 chargeable weight, RG09 Incoterms ────────────────────────────────────────────────────


def chargeable_weight(s: Shipment) -> Decimal:
    """RG08 air: max(gross, m³ × P10); road: max(gross, m³ × P11); sea / rail: max(gross, m³ × 1 000) (W/M)."""
    agg = s.packages.aggregate(w=Sum("gross_weight_kg"), v=Sum("volume_m3"))
    gross, vol = agg["w"] or ZERO, agg["v"] or ZERO
    factor = {"air": _p("weight.air_factor", s.entity_id), "road": _p("weight.road_factor", s.entity_id)}.get(
        s.mode, 1000
    )
    return max(gross, (vol * Decimal(str(factor))).quantize(CENT, ROUND_HALF_UP))


def refresh_weight(pkg: Package) -> None:
    s = pkg.shipment
    Shipment.objects.filter(pk=s.pk).update(chargeable_weight=chargeable_weight(s))


def validate_package(pkg: Package) -> None:
    require(pkg.gross_weight_kg > 0, "RG08", _("The gross weight must be positive."), "gross_weight_kg")
    require(pkg.shipment.status not in Shipment.FINAL, "RG08", _("The file is closed."))


def incoterm_split(code: str, entity_id: int) -> dict:
    """RG09 who pays the main carriage and the insurance under an Incoterm (from the Incoterm reference)."""
    rule = Incoterm.objects.filter(entity_id=entity_id, code=code).first()
    if rule is None:
        return {"freight": "buyer", "insurance": "buyer"}
    return {
        "freight": "seller" if rule.seller_pays_freight else "buyer",
        "insurance": "seller" if rule.seller_pays_insurance else "buyer",
    }


def validate_shipment(s: Shipment) -> None:
    rule = Incoterm.objects.filter(entity_id=s.entity_id, code=s.incoterm).first()
    require(
        not (rule and rule.sea_only and s.mode not in ("sea",)),
        "RG09",
        _("%(c)s is for sea and inland waterway transport only.") % {"c": s.incoterm},
        "incoterm",
    )
    require(
        not s.regime_id or s.regime.direction == s.direction,
        "RG07",
        _("The customs regime does not match the direction."),
        "regime",
    )


def validate_quote_line(ln: QuotationLine) -> None:
    """RG09 the buyer's side does not quote the main carriage when the seller pays it (and vice versa)."""
    q = ln.quotation
    require(q.status == "draft", "RG10", _("The quotation is sent."))
    if ln.kind in ("freight", "insurance"):
        payer = incoterm_split(q.incoterm, q.entity_id)[ln.kind]
        ours = "buyer" if q.direction == "import" else "seller"
        require(
            payer == ours,
            "RG09",
            _("Under %(c)s the %(k)s is paid by the other party.") % {"c": q.incoterm, "k": ln.get_kind_display()},
            "kind",
        )


# ── RG10 quotations ───────────────────────────────────────────────────────────────────────────


def guard_send_quote(q: Quotation, actor, data) -> None:
    require(q.lines.exists(), "RG10", _("The quotation has no line."))
    q.total = q.lines.aggregate(t=Sum("amount"))["t"] or ZERO
    q.valid_until = _today() + dt.timedelta(days=int(_p("quote.validity_days", q.entity_id)))


def guard_accept_quote(q: Quotation, actor, data) -> None:
    require(not q.valid_until or q.valid_until >= _today(), "RG10", _("The quotation has expired."))


def effect_accept_quote(q: Quotation, actor, data) -> None:
    """RG10 acceptance opens the file and copies the lines as estimated charges."""
    from omni.vertical import assign_number

    s = Shipment(
        entity_id=q.entity_id,
        customer=q.customer,
        direction=q.direction,
        mode=q.mode,
        incoterm=q.incoterm,
        origin=q.origin,
        destination=q.destination,
        goods_description=q.goods_description,
        created_by=actor,
    )
    assign_number(s, module=M, setting="numbering.shipment_pattern", name="shipment")
    s.save()
    for ln in q.lines.all():
        Charge.objects.create(
            entity_id=q.entity_id,
            shipment=s,
            label=ln.label,
            amount=ln.amount,
            cost=ln.cost,
            kind="disbursement" if ln.kind in ("disbursement",) else "service",
            estimated=True,
            created_by=actor,
        )
    _event(s, "opened", actor, note=_("From quotation %(n)s") % {"n": q.number})
    q.shipment = s


def expire_quotes(entity_id=None) -> int:
    qs = Quotation.objects.filter(status="sent", valid_until__lt=_today())
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    return qs.update(status="expired", status_reason=_("Validity date passed."))


# ── RG04, RG11, RG12 free time: demurrage, storage, detention ─────────────────────────────────


def _tiered(days: int, rate: Decimal, tier_days: int, rate_after: Decimal) -> Decimal:
    first = min(days, tier_days)
    return rate * first + (rate_after or rate) * max(0, days - tier_days)


def demurrage(c: Container, on=None) -> dict:
    """RG04 demurrage days = discharge → gate-out (or empty return, or today) − free days; carrier tariff in two
    tiers, else P02 / P03 by size."""
    if not c.discharged_on:
        return {"days": 0, "amount": ZERO}
    end = c.gate_out_on or c.returned_on or on or _today()
    days = max(0, (end - c.discharged_on).days - c.free_days)
    rule = (
        FreeTimeRule.objects.filter(carrier_id=c.shipment.carrier_ref_id, kind="demurrage", size=c.size).first()
        if c.shipment.carrier_ref_id
        else None
    )
    if rule:
        return {"days": days, "amount": _tiered(days, rule.rate, rule.tier_days, rule.rate_after)}
    rate = Decimal(str(_p("demurrage.daily_rate_20" if c.size == "20" else "demurrage.daily_rate_40", c.entity_id)))
    return {"days": days, "amount": rate * days}


def detention(c: Container, on=None) -> dict:
    """RG12 detention days = gate-out → empty return (or today) − the carrier's detention free days."""
    if not c.gate_out_on or not c.shipment.carrier_ref_id:
        return {"days": 0, "amount": ZERO}
    rule = FreeTimeRule.objects.filter(carrier_id=c.shipment.carrier_ref_id, kind="detention", size=c.size).first()
    if rule is None:
        return {"days": 0, "amount": ZERO}
    end = c.returned_on or on or _today()
    days = max(0, (end - c.gate_out_on).days - rule.free_days)
    return {"days": days, "amount": _tiered(days, rule.rate, rule.tier_days, rule.rate_after)}


def storage(c: Container, on=None) -> dict:
    """RG11 terminal storage (magasinage) = discharge → gate-out (or today) − terminal free days × rate by size."""
    t = c.shipment.terminal
    if not c.discharged_on or t is None:
        return {"days": 0, "amount": ZERO}
    end = c.gate_out_on or on or _today()
    days = max(0, (end - c.discharged_on).days - t.storage_free_days)
    return {"days": days, "amount": (t.storage_rate_20 if c.size == "20" else t.storage_rate_40) * days}


def free_time(c: Container) -> dict:
    return {
        k: {"days": v["days"], "amount": str(v["amount"])}
        for k, v in (("demurrage", demurrage(c)), ("detention", detention(c)), ("storage", storage(c)))
    }


def add_free_time_charges(s: Shipment, actor) -> None:
    labels = {"demurrage": _("Demurrage"), "detention": _("Detention"), "storage": _("Terminal storage")}
    for c in s.containers.all():
        for kind, fn in (("demurrage", demurrage), ("detention", detention), ("storage", storage)):
            d = fn(c)
            if d["amount"]:
                Charge.objects.get_or_create(
                    entity_id=s.entity_id,
                    shipment=s,
                    kind="disbursement",
                    label=f"{labels[kind]} {c.number} — {d['days']} " + _("day(s)"),
                    defaults={"amount": d["amount"], "cost": d["amount"], "created_by": actor},
                )


add_demurrage = add_free_time_charges  # v0.1 name


def free_time_alerts(entity_id=None, on=None) -> list[dict]:
    """RG17 containers whose demurrage free time ends within P08 days (or has ended) and still in the terminal."""
    on = on or _today()
    qs = Container.objects.filter(
        discharged_on__isnull=False,
        gate_out_on__isnull=True,
        returned_on__isnull=True,
        shipment__status__in=["opened", "documents", "declared", "released"],
    )
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    out = []
    for c in qs.select_related("shipment"):
        ends = c.discharged_on + dt.timedelta(days=c.free_days)
        if (ends - on).days <= int(_p("demurrage.alert_days", c.entity_id)):
            out.append(
                {
                    "container": c.number,
                    "shipment": c.shipment.number,
                    "free_time_ends": ends.isoformat(),
                    "days_left": (ends - on).days,
                    "entity_id": c.entity_id,
                    "id": c.pk,
                }
            )
    return out


# ── RG13 advances, RG14 subcontracting ───────────────────────────────────────────────────────


def balance(s: Shipment) -> dict:
    """RG13 advances received − disbursements paid on the customer's behalf."""
    adv = s.advances.aggregate(t=Sum("amount"))["t"] or ZERO
    paid = s.charges.filter(kind="disbursement", estimated=False).aggregate(t=Sum("amount"))["t"] or ZERO
    return {"advances": adv, "disbursements": paid, "available": adv - paid}


def balance_action(s: Shipment, actor=None, data=None) -> dict:
    return {k: str(v) for k, v in balance(s).items()}


def validate_advance(a: Advance) -> None:
    require(a.amount > 0, "RG13", _("The amount must be positive."), "amount")
    require(a.shipment.status != "closed", "RG13", _("The file is closed."))


def validate_charge(c: Charge) -> None:
    require(c.shipment.status not in Shipment.FINAL, "RG05", _("The file is closed."))
    require(
        c.kind != "disbursement" or c.estimated or c.receipt,
        "RG05",
        _("A disbursement needs its supporting receipt."),
        "receipt",
    )


def guard_done_subcontract(sc: Subcontract, actor, data) -> None:
    sc.supplier_invoice = data.get("supplier_invoice") or sc.supplier_invoice
    require(bool(sc.supplier_invoice), "RG14", _("Enter the supplier's invoice."), "supplier_invoice")


def effect_done_subcontract(sc: Subcontract, actor, data) -> None:
    """RG14 a completed subcontract becomes a charge: at cost as a disbursement, or at its resale price as a
    service."""
    is_disb = sc.rebill_as == "disbursement"
    Charge.objects.create(
        entity_id=sc.entity_id,
        shipment_id=sc.shipment_id,
        kind=sc.rebill_as,
        label=sc.service,
        amount=sc.cost if is_disb else (sc.resale_price or sc.cost),
        cost=sc.cost,
        receipt=sc.supplier_invoice,
        supplier_id=sc.supplier_id,
        created_by=actor,
    )


# ── RG15 haulage ──────────────────────────────────────────────────────────────────────────────


def validate_haulage(h: Haulage) -> None:
    require(
        h.shipment.status in ("released", "delivered") or h.shipment.direction == "export",
        "RG15",
        _("The goods are not released by customs."),
        "shipment",
    )
    require(
        not h.container_id or h.container.shipment_id == h.shipment_id,
        "RG15",
        _("The container belongs to another file."),
        "container",
    )


def effect_depart_haulage(h: Haulage, actor, data) -> None:
    h.departed_at = timezone.now()
    if h.container_id and not h.container.gate_out_on:
        Container.objects.filter(pk=h.container_id).update(gate_out_on=_today())
    _event(h.shipment, "out_for_delivery", actor, note=h.truck_plate)


def guard_deliver_haulage(h: Haulage, actor, data) -> None:
    h.received_by = data.get("received_by") or h.received_by
    require(bool(h.received_by), "RG15", _("Enter who received the goods (proof of delivery)."), "received_by")


def effect_deliver_haulage(h: Haulage, actor, data) -> None:
    h.delivered_at = timezone.now()
    _event(h.shipment, "pod", actor, location=h.delivery_address, note=h.received_by)
    if h.cost:
        Charge.objects.get_or_create(
            entity_id=h.entity_id,
            shipment_id=h.shipment_id,
            kind="service",
            label=_("Haulage to %(a)s") % {"a": h.delivery_address},
            defaults={"amount": h.cost, "cost": h.cost, "created_by": actor},
        )


# ── RG05 closing, RG06 tracking, RG18 margin ──────────────────────────────────────────────────


def guard_close(s: Shipment, actor, data) -> None:
    """RG05 closing invoices disbursements at cost without tax and services with tax (module 17); estimates are
    never invoiced; the customer's unused advance is deducted."""
    add_free_time_charges(s, actor)
    require(not s.subcontracts.filter(status="ordered").exists(), "RG14", _("A subcontract is still open."))
    real = s.charges.filter(estimated=False)
    require(real.exists(), "RG05", _("No charge to invoice."))
    rate = _p("service.tax_rate", s.entity_id)
    lines = [
        {"label": c.label, "quantity": 1, "unit_price": c.amount, "tax_rate": 0 if c.kind == "disbursement" else rate}
        for c in real
    ]
    adv = s.advances.aggregate(t=Sum("amount"))["t"] or ZERO
    if adv:
        lines.append({"label": _("Advances received"), "quantity": 1, "unit_price": -adv, "tax_rate": 0})
    s.invoice = bill(
        entity_id=s.entity_id, customer=s.customer, lines=lines, actor=actor, origin=f"{M}.shipment:{s.pk}"
    )


def track(s: Shipment, actor, data) -> Shipment:
    """F06 add a tracking event (RG06 every transition also adds one, see effect_track)."""
    _event(
        s,
        data.get("code") or "note",
        actor,
        location=data.get("location", ""),
        note=data.get("note", ""),
        visible=data.get("visible", True) is not False,
    )
    return s


def tracking(s: Shipment, actor=None, data=None) -> dict:
    """R01 customer-visible tracking of a file."""
    return {
        "number": s.number,
        "status": s.status,
        "eta": s.eta.isoformat() if s.eta else None,
        "events": [
            {"date": e.date.isoformat(), "location": e.location, "event": e.code, "note": e.note}
            for e in s.events.filter(visible_to_customer=True)
        ],
    }


def effect_track(code: str):
    def effect(s: Shipment, actor, data) -> None:
        if code == "arrived":
            s.arrived_on = s.arrived_on or _today()
        _event(s, code, actor, location=data.get("location", ""))

    return effect


def margin(s: Shipment, actor=None, data=None) -> dict:
    """R02 / RG18 services (margin) vs disbursements (pass-through); margin = services − their cost."""
    real = s.charges.filter(estimated=False)
    by = dict(real.values("kind").annotate(t=Sum("amount")).values_list("kind", "t"))
    services = by.get("service", ZERO)
    cost = real.filter(kind="service").aggregate(t=Sum("cost"))["t"] or ZERO
    est = s.charges.filter(estimated=True).aggregate(t=Sum("amount"))["t"] or ZERO
    return {
        "disbursements": str(by.get("disbursement", ZERO)),
        "services": str(services),
        "services_cost": str(cost),
        "margin": str(services - cost),
        "quoted": str(est),
    }


# ── RG16 cargo claims ─────────────────────────────────────────────────────────────────────────


def validate_claim(c: CargoClaim) -> None:
    require(c.amount_claimed >= 0, "RG16", _("The amount must not be negative."), "amount_claimed")
    require(
        c.shipment.status in ("released", "delivered", "closed"),
        "RG16",
        _("A claim is made once the goods are delivered."),
        "shipment",
    )


def late_notice(c: CargoClaim) -> bool:
    """RG16 notice to the carrier later than P09 days after delivery (rights may be lost)."""
    pod = c.shipment.events.filter(code__in=("pod", "delivered")).order_by("date").first()
    return bool(pod and (c.found_on - pod.date.date()).days > int(_p("claim.notice_days", c.entity_id)))


def guard_file_claim(c: CargoClaim, actor, data) -> None:
    require(bool(c.description), "RG16", _("Describe the damage."))
    if late_notice(c):
        c.status_reason = _("Notice given after the contractual delay.")


def guard_settle_claim(c: CargoClaim, actor, data) -> None:
    amt = Decimal(str(data.get("amount_settled") or "0"))
    require(0 <= amt <= c.amount_claimed, "RG16", _("The settled amount exceeds the claim."), "amount_settled")
    c.amount_settled = amt


# ── Reports and daily task ────────────────────────────────────────────────────────────────────


def files_by_status(entity_id: int) -> list[dict]:
    """R03 files by status and mode."""
    rows = (
        Shipment.objects.filter(entity_id=entity_id).values("status", "mode").annotate(n=Count("id")).order_by("status")
    )
    return [{"status": r["status"], "mode": r["mode"], "count": r["n"]} for r in rows]


def free_time_exposure(entity_id: int) -> dict:
    """R04 demurrage, detention and storage accrued on containers not yet returned."""
    tot = {"demurrage": ZERO, "detention": ZERO, "storage": ZERO}
    for c in Container.objects.filter(entity_id=entity_id, returned_on__isnull=True).select_related(
        "shipment", "shipment__terminal"
    ):
        tot["demurrage"] += demurrage(c)["amount"]
        tot["detention"] += detention(c)["amount"]
        tot["storage"] += storage(c)["amount"]
    return {k: str(v) for k, v in tot.items()}


def daily(on=None) -> dict:
    """Scheduled task: expire quotations, raise free-time alerts (N01)."""
    expired = expire_quotes()
    alerts = free_time_alerts(on=on)
    for a in alerts:
        c = Container.objects.get(pk=a["id"])
        emit("freight_forwarding.container.free_time_ending", payload(c, None, **{k: a[k] for k in a if k != "id"}))
    return {"quotes_expired": expired, "alerts": len(alerts)}
