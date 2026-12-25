"""Rules of module 49 Garage v0.2 (RG01–RG20, docs/02-fonctionnalites.md §2.4).

Workflows call the guards and effects below; the actions of the API call the other public functions with the
signature `fn(obj, actor, data)`. Other modules use only `open_repair_order` (interface, docs/03 §3.8)."""

from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import add_months, bill, emit, payload, purchase, require, stock_move

from .models import (
    Booking,
    CheckIn,
    CourtesyLoan,
    Job,
    Operation,
    PartRequest,
    QualityCheck,
    Quote,
    RecallCampaign,
    RecallMatch,
    RepairLine,
    RepairOrder,
    ServiceReminder,
    Sublet,
    TimeEntry,
    Vehicle,
    Warranty,
    WarrantyClaim,
)

M = "garage"
OPEN = ("draft", "quoted", "approved", "in_progress", "waiting_parts", "done")
WORK = ("draft", "quoted", "approved", "in_progress", "waiting_parts")
VIN_CHARS = re.compile(r"[A-HJ-NPR-Z0-9]{17}")
VIN_VALUES = dict(
    zip("ABCDEFGHJKLMNPRSTUVWXYZ", [1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9], strict=True)
)
VIN_WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _d(value) -> Decimal:
    return Decimal(str(value or 0))


def _user(data: dict, key: str, default):
    from django.contrib.auth import get_user_model

    uid = data.get(key)
    return get_user_model().objects.get(pk=uid) if uid else default


# ── SD02 Vehicles ─────────────────────────────────────────────────────────────────────────────


def vin_check_digit(vin: str) -> str:
    total = sum((int(c) if c.isdigit() else VIN_VALUES[c]) * w for c, w in zip(vin, VIN_WEIGHTS, strict=True))
    r = total % 11
    return "X" if r == 10 else str(r)


def validate_vehicle(v: Vehicle) -> None:
    """RG20 VIN: 17 characters without I, O, Q (ISO 3779); check digit (9th) verified when P15 asks for it."""
    v.plate = v.plate.strip().upper().replace(" ", "-")
    if v.vin:
        v.vin = v.vin.strip().upper()
        require(bool(VIN_CHARS.fullmatch(v.vin)), "RG20", _("A VIN has 17 characters, without I, O or Q."), "vin")
        if _p("vin.check_digit", v.entity_id):
            require(v.vin[8] == vin_check_digit(v.vin), "RG20", _("The VIN check digit is wrong."), "vin")
    require(not v.year or 1950 <= v.year <= timezone.localdate().year + 1, "RG20", _("Implausible year."), "year")


def match_recalls(v: Vehicle) -> list[RecallMatch]:
    """RG18 open manufacturer recalls that concern this vehicle (make, model, years, VIN prefix)."""
    out = []
    today = timezone.localdate()
    for c in RecallCampaign.objects.filter(entity_id=v.entity_id, is_active=True, make__iexact=v.make).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=today)
    ):
        if c.model and c.model.lower() != (v.model or "").lower():
            continue
        if v.year and ((c.year_from and v.year < c.year_from) or (c.year_to and v.year > c.year_to)):
            continue
        if c.vin_prefix and not (v.vin or "").startswith(c.vin_prefix.upper()):
            continue
        m, _c = RecallMatch.objects.get_or_create(entity_id=v.entity_id, campaign=c, vehicle=v)
        out.append(m)
    return out


def scan_recalls(c: RecallCampaign, actor=None, data=None) -> dict:
    """F17 run a campaign against the whole vehicle base."""
    n = 0
    for v in Vehicle.objects.filter(entity_id=c.entity_id, make__iexact=c.make, archived_at__isnull=True):
        n += any(m.campaign_id == c.pk for m in match_recalls(v))
    return {"matched": n, "open": c.matches.exclude(status="done").count()}


def vehicle_history(v: Vehicle, actor=None, data=None) -> dict:
    """R01 repair history with running warranties and open recalls."""
    today = timezone.localdate()
    orders = [
        {
            "order": o.number,
            "date": o.date_in.isoformat(),
            "mileage": o.mileage_in,
            "status": o.status,
            "total": str(o.total),
            "complaint": o.complaint,
        }
        for o in v.orders.exclude(status="cancelled").order_by("-date_in")
    ]
    warranties = [
        {"description": w.description, "until": w.end.isoformat(), "km_limit": w.km_limit}
        for w in v.warranties.filter(end__gte=today)
    ]
    recalls = [m.campaign.name for m in match_recalls(v) if m.status != "done"]
    return {"vehicle": str(v), "mileage": v.mileage, "orders": orders, "warranties": warranties, "recalls": recalls}


# ── SD03 Bookings and check-in ────────────────────────────────────────────────────────────────


def validate_booking(b: Booking) -> None:
    """RG19 a bay holds one booking at a time; bookings only in the future."""
    if b.pk is None:
        require(
            b.start >= timezone.now() - dt.timedelta(hours=1), "RG19", _("The appointment is in the past."), "start"
        )
    if b.bay_id:
        end = b.start + dt.timedelta(hours=float(b.hours))
        clash = [
            x
            for x in Booking.objects.filter(
                entity_id=b.entity_id, bay_id=b.bay_id, status="booked", start__date=b.start.date()
            ).exclude(pk=b.pk)
            if x.start < end and b.start < x.start + dt.timedelta(hours=float(x.hours))
        ]
        require(not clash, "RG19", _("The bay is already booked at this time."), "bay")


def effect_arrive(b: Booking, actor, data) -> None:
    """F03 the booked car arrives: a repair order is opened with the booking request."""
    o = new_order(
        vehicle=b.vehicle,
        complaint=b.request,
        mileage=int(data.get("mileage") or b.vehicle.mileage),
        source="booking",
        source_ref=f"{M}.booking:{b.pk}",
        actor=actor,
        bay=b.bay,
    )
    b.order = o


def checkin(o: RepairOrder, actor, data) -> dict:
    """F04 walk-around at reception, signed by the customer; shows open recalls of the vehicle (RG18)."""
    require(o.status in ("draft", "quoted"), "RG02", _("The vehicle is already in the workshop."))
    ci, _c = CheckIn.objects.update_or_create(
        entity_id=o.entity_id,
        order=o,
        defaults={
            "at": timezone.now(),
            "fuel_eighths": int(data.get("fuel_eighths") or 4),
            "damages": data.get("damages") or "",
            "belongings": data.get("belongings") or "",
            "signed_by": data.get("signed_by") or "",
            "created_by": actor,
        },
    )
    if ci.signed_by:
        CheckIn.objects.filter(pk=ci.pk).update(signed_at=timezone.now())
    return {"checkin": ci.pk, "recalls": [m.campaign.name for m in match_recalls(o.vehicle) if m.status != "done"]}


# ── SD04 Repair orders and quotes ─────────────────────────────────────────────────────────────


def validate_order(o: RepairOrder) -> None:
    """RG01 the arrival mileage never goes below the last known one."""
    require(
        o.mileage_in >= Vehicle.objects.get(pk=o.vehicle_id).mileage,
        "RG01",
        _("Mileage below the last recorded one."),
        "mileage_in",
    )
    if not o.promised_on and o.date_in:
        o.promised_on = o.date_in + dt.timedelta(days=int(_p("order.default_days", o.entity_id)))


@transaction.atomic
def new_order(
    *,
    vehicle: Vehicle,
    complaint: str,
    mileage: int,
    source: str = "walk_in",
    source_ref: str = "",
    actor=None,
    bay=None,
) -> RepairOrder:
    from omni.vertical import assign_number

    o = RepairOrder(
        entity_id=vehicle.entity_id,
        vehicle=vehicle,
        date_in=timezone.localdate(),
        mileage_in=max(mileage, vehicle.mileage),
        complaint=complaint,
        source=source,
        source_ref=source_ref,
        bay=bay,
        created_by=actor,
    )
    validate_order(o)
    assign_number(o, module=M, setting="numbering.order_pattern", name="order", on=o.date_in)
    o.save()
    return o


def open_repair_order(
    *,
    entity_id: int,
    plate: str,
    complaint: str,
    mileage: int = 0,
    owner=None,
    make: str = "",
    source: str = "internal",
    source_ref: str = "",
    actor=None,
) -> RepairOrder:
    """Interface for 63 Location and 64 Voyageurs: put a vehicle of theirs in the workshop (created if new)."""
    v = Vehicle.objects.filter(entity_id=entity_id, plate=plate.strip().upper().replace(" ", "-")).first()
    if v is None:
        require(owner is not None, "RG01", _("Unknown vehicle: the owner is needed to create it."))
        v = Vehicle(entity_id=entity_id, customer=owner, plate=plate, make=make or "—", created_by=actor)
        validate_vehicle(v)
        v.save()
    return new_order(vehicle=v, complaint=complaint, mileage=mileage, source=source, source_ref=source_ref, actor=actor)


def recompute(o: RepairOrder) -> Decimal:
    total = sum((ln.amount for ln in o.lines.all()), Decimal("0"))
    RepairOrder.objects.filter(pk=o.pk).update(total=total)
    o.total = total
    return total


def _accepted_quote(o: RepairOrder) -> Quote | None:
    return o.quotes.filter(status="accepted").order_by("-version").first()


def guard_quote(o: RepairOrder, actor, data) -> None:
    """RG08 a quote is a frozen version of the lines; a new one supersedes the open one."""
    require(o.lines.exists(), "RG03", _("The quote has no line."))
    make_quote(o, actor)


def make_quote(o: RepairOrder, actor) -> Quote:
    total = recompute(o)
    Quote.objects.filter(order=o, status="sent").update(status="superseded")
    last = o.quotes.order_by("-version").values_list("version", flat=True).first() or 0
    lines = [
        {
            "kind": ln.kind,
            "description": ln.description,
            "quantity": str(ln.quantity),
            "unit_price": str(ln.unit_price),
            "amount": str(ln.amount),
        }
        for ln in o.lines.all()
    ]
    return Quote.objects.create(
        entity_id=o.entity_id,
        order=o,
        version=last + 1,
        total=total,
        lines=lines,
        valid_until=timezone.localdate() + dt.timedelta(days=int(_p("quote.validity_days", o.entity_id))),
        created_by=actor,
    )


def requote(o: RepairOrder, actor, data) -> dict:
    """F06 new version of the quote while the work is in progress (extra work found)."""
    require(o.status in WORK, "RG08", _("The order is closed."))
    q = make_quote(o, actor)
    if o.status in ("approved", "in_progress", "waiting_parts"):
        emit("garage.quote.revised", payload(q, actor, order=o.number, total=str(q.total)))
    return {"quote": q.pk, "version": q.version, "total": str(q.total)}


def guard_approve(o: RepairOrder, actor, data) -> None:
    """RG08 only the latest, unexpired version can be accepted; the signer's name is kept."""
    q = o.quotes.filter(status="sent").order_by("-version").first()
    require(q is not None, "RG08", _("There is no quote to accept."))
    require(q.valid_until >= timezone.localdate(), "RG08", _("The quote has expired: issue a new version."))
    q.status, q.decided_at = "accepted", timezone.now()
    q.accepted_by = (data.get("accepted_by") or "").strip() or str(o.vehicle.customer)
    q.save(update_fields=["status", "decided_at", "accepted_by"])


def accept_quote(q: Quote, actor, data) -> dict:
    """F06 the customer accepts a revised version while the car is already in the workshop."""
    require(q.status == "sent", "RG08", _("This version is not open."))
    require(q.valid_until >= timezone.localdate(), "RG08", _("The quote has expired: issue a new version."))
    q.status, q.decided_at = "accepted", timezone.now()
    q.accepted_by = (data.get("accepted_by") or "").strip() or str(q.order.vehicle.customer)
    q.save(update_fields=["status", "decided_at", "accepted_by"])
    Quote.objects.filter(order=q.order, status="accepted", version__lt=q.version).update(status="superseded")
    return {"accepted": q.version}


def refuse_quote(q: Quote, actor, data) -> dict:
    require(q.status == "sent", "RG08", _("This version is not open."))
    q.status, q.decided_at, q.status_reason = "refused", timezone.now(), data.get("reason") or ""
    q.save(update_fields=["status", "decided_at", "status_reason"])
    return {"refused": q.version}


def guard_start(o: RepairOrder, actor, data) -> None:
    """RG03 above P03 the customer must have accepted a quote before work starts; RG11 one order per bay."""
    total = recompute(o)
    threshold = _d(_p("quote.approval_threshold", o.entity_id))
    require(
        _accepted_quote(o) is not None or total < threshold, "RG03", _("The customer must approve the quote first.")
    )
    if o.bay_id:
        busy = RepairOrder.objects.filter(entity_id=o.entity_id, bay_id=o.bay_id, status="in_progress").exclude(pk=o.pk)
        require(not busy.exists(), "RG11", _("The bay is taken by another order."))


def guard_wait(o: RepairOrder, actor, data) -> None:
    """RG12 waiting for parts only with an open part request."""
    require(
        o.part_requests.filter(status__in=("requested", "ordered")).exists(),
        "RG12",
        _("No part is awaited for this order."),
    )


def guard_resume(o: RepairOrder, actor, data) -> None:
    require(
        not o.part_requests.filter(status__in=("requested", "ordered")).exists(), "RG12", _("Parts are still awaited.")
    )


def guard_finish(o: RepairOrder, actor, data) -> None:
    """RG09 the work may exceed the accepted quote by P08 % at most; RG13 sublet work back; jobs closed."""
    total = recompute(o)
    q = _accepted_quote(o)
    if q is not None:
        ceiling = q.total * (1 + _d(_p("quote.tolerance_percent", o.entity_id)) / 100)
        require(total <= ceiling, "RG09", _("The work exceeds the accepted quote: have a new version accepted first."))
    require(not o.sublets.filter(status__in=("requested", "sent")).exists(), "RG13", _("Sublet work is not back yet."))
    require(not o.jobs.filter(status__in=("todo", "in_progress")).exists(), "RG10", _("Some jobs are not finished."))


def effect_done(o: RepairOrder, actor, data) -> None:
    """RG04 parts leave the stock (module 19); RG05 vehicle mileage and next service; RG17 next reminder."""
    for line in o.lines.filter(kind="part", stock_move_id__isnull=True):
        move = stock_move(
            entity_id=o.entity_id,
            product=line.product,
            quantity=line.quantity,
            kind="issue",
            reference=f"{M}:{o.number}",
            actor=actor,
        )
        RepairLine.objects.filter(pk=line.pk).update(stock_move_id=move.pk)
    v = o.vehicle
    v.mileage, v.mileage_on = max(v.mileage, o.mileage_in), timezone.localdate()
    km = v.service_plan.interval_km if v.service_plan_id else int(_p("service.interval_km", o.entity_id))
    months = v.service_plan.interval_months if v.service_plan_id else int(_p("service.interval_months", o.entity_id))
    if km and (v.next_service_km is None or v.next_service_km <= v.mileage):
        v.next_service_km = v.mileage + km
    if months and (v.next_service_date is None or v.next_service_date <= timezone.localdate()):
        v.next_service_date = add_months(timezone.localdate(), months)
    v.save(update_fields=["mileage", "mileage_on", "next_service_km", "next_service_date"])
    RecallMatch.objects.filter(vehicle=v, order=o).update(status="done")
    recompute(o)


def guard_deliver(o: RepairOrder, actor, data) -> None:
    """RG14 a passed quality control when P09 requires it; RG15 courtesy car back first."""
    if _p("qc.required", o.entity_id):
        last = o.quality_checks.first()
        require(last is not None and last.result == "passed", "RG14", _("A passed quality control is required."))
    require(not o.courtesy_loans.filter(status="out").exists(), "RG15", _("The courtesy vehicle is not back."))


def effect_deliver(o: RepairOrder, actor, data) -> None:
    """RG06 delivery invoices what is not under warranty (module 17); RG07 warranties are recorded."""
    rate = _p("invoice.tax_rate", o.entity_id)
    lines = [ln for ln in o.lines.all() if ln.amount > 0]
    if lines:
        o.invoice = bill(
            entity_id=o.entity_id,
            customer=o.vehicle.customer,
            actor=actor,
            origin=f"{M}.order:{o.pk}",
            lines=[
                {
                    "label": ln.description,
                    "quantity": ln.quantity,
                    "unit_price": ln.unit_price,
                    "tax_rate": rate,
                    **({"product": ln.product} if ln.product_id else {}),
                }
                for ln in lines
            ],
        )
    o.delivered_at = timezone.now()
    km = int(_p("warranty.km", o.entity_id)) or None
    today = timezone.localdate()
    for ln in o.lines.filter(warranty_days__gt=0, under_warranty=False):
        Warranty.objects.get_or_create(
            entity_id=o.entity_id,
            line=ln,
            defaults={
                "vehicle": o.vehicle,
                "order": o,
                "description": ln.description,
                "start": today,
                "end": today + dt.timedelta(days=ln.warranty_days),
                "km_limit": o.mileage_in + km if km else None,
                "created_by": actor,
            },
        )


# ── SD05 Work: jobs, clocking, parts, sublet, quality ─────────────────────────────────────────


def validate_job(j: Job) -> None:
    """F07 a job from the catalogue takes its standard time and trade; RG02 only on an open order."""
    require(j.order.status in WORK, "RG02", _("The order is closed."))
    if j.operation_id:
        op = j.operation
        j.description = j.description or op.name
        j.rate_id = j.rate_id or op.rate_id
        if j.pk is None and j.standard_hours == Decimal("1"):
            j.standard_hours = op.standard_hours
    require(bool(j.description), "RG02", _("Describe the job or choose an operation."), "description")


def sync_job_line(j: Job) -> None:
    """The billed labour line of a job follows its standard time and trade rate (RG02)."""
    rate = j.rate.hourly_rate if j.rate_id else _d(_p("labour.hourly_rate", j.entity_id))
    warranty = (
        j.operation.warranty_days
        if j.operation_id and j.operation.warranty_days
        else int(_p("warranty.days", j.entity_id))
    )
    if j.status == "cancelled":
        RepairLine.objects.filter(job=j).delete()
    else:
        RepairLine.objects.update_or_create(
            entity_id=j.entity_id,
            job=j,
            kind="labour",
            defaults={
                "order": j.order,
                "description": j.description,
                "quantity": j.standard_hours,
                "unit_price": rate,
                "technician": j.technician,
                "warranty_days": warranty,
                "under_warranty": j.order.source == "warranty",
            },
        )
    recompute(j.order)


def add_catalogue_parts(j: Job, actor, data) -> dict:
    """F07 adds the usual parts of the operation; a part out of stock becomes a part request (RG12)."""
    from modules.products.models import Product
    from modules.stock.services import available

    added, requested = 0, 0
    for item in j.operation.parts if j.operation_id else []:
        p = Product.objects.filter(entity_id=j.entity_id, code=item.get("product_code")).first()
        if p is None:
            continue
        qty = _d(item.get("quantity") or 1)
        line = RepairLine(
            entity_id=j.entity_id,
            order=j.order,
            job=None,
            kind="part",
            product=p,
            description=p.name,
            quantity=qty,
            created_by=actor,
        )
        validate_line(line)
        line.save()
        added += 1
        if available(p) < qty:
            PartRequest.objects.create(entity_id=j.entity_id, order=j.order, product=p, quantity=qty, created_by=actor)
            requested += 1
    recompute(j.order)
    return {"parts": added, "requested": requested}


def clock_in(j: Job, actor, data) -> dict:
    """RG10 one running clock per technician; the job and the order move to « in progress »."""
    tech = _user({"technician_id": data.get("technician_id")}, "technician_id", j.technician or actor)
    require(j.status in ("todo", "in_progress"), "RG10", _("The job is closed."))
    require(
        j.order.status in ("approved", "in_progress", "draft", "quoted"), "RG03", _("Start the order before clocking.")
    )
    require(
        not TimeEntry.objects.filter(technician=tech, ended_at__isnull=True).exists(),
        "RG10",
        _("This technician is already clocked on another job."),
    )
    t = TimeEntry.objects.create(
        entity_id=j.entity_id, job=j, technician=tech, started_at=timezone.now(), created_by=actor
    )
    Job.objects.filter(pk=j.pk).update(status="in_progress", technician=tech)
    return {"clock": t.pk}


def clock_out(j: Job, actor, data) -> dict:
    t = j.times.filter(ended_at__isnull=True).first()
    require(t is not None, "RG10", _("Nobody is clocked on this job."))
    t.ended_at = timezone.now()
    t.hours = (Decimal((t.ended_at - t.started_at).total_seconds()) / 3600).quantize(Decimal("0.01"))
    t.save(update_fields=["ended_at", "hours"])
    worked = j.times.aggregate(h=Sum("hours"))["h"] or Decimal("0")
    Job.objects.filter(pk=j.pk).update(worked_hours=worked)
    if data.get("finished"):
        Job.objects.filter(pk=j.pk).update(status="done")
    return {"hours": str(t.hours), "worked": str(worked)}


def finish_job(j: Job, actor, data) -> dict:
    require(j.status in ("todo", "in_progress"), "RG10", _("The job is closed."))
    require(not j.times.filter(ended_at__isnull=True).exists(), "RG10", _("Clock out first."))
    Job.objects.filter(pk=j.pk).update(status="done")
    return {"status": "done"}


def cancel_job(j: Job, actor, data) -> dict:
    require(j.status == "todo", "RG10", _("Only a job not started can be cancelled."))
    j.status = "cancelled"
    j.save(update_fields=["status"])
    sync_job_line(j)
    return {"status": "cancelled"}


def validate_line(line: RepairLine) -> None:
    """RG02 lines change only before the work is done; labour priced at P02 by default; part price from catalogue."""
    require(line.order.status in WORK, "RG02", _("The order is closed."))
    if line.kind == "labour" and not line.unit_price:
        line.unit_price = _d(_p("labour.hourly_rate", line.entity_id))
    if line.kind == "part" and not line.unit_price and line.product_id:
        line.unit_price = line.product.sale_price
    if not line.warranty_days:
        line.warranty_days = int(_p("warranty.days", line.entity_id))
    if line.order.source == "warranty":
        line.under_warranty = True


def order_part(pr: PartRequest, actor, data) -> dict:
    """F09 a purchase order to the supplier (module 18) for the missing part."""
    require(pr.status == "requested", "RG12", _("This request is already handled."))
    require(pr.supplier_id is not None, "RG12", _("Choose the supplier first."))
    from django.apps import apps

    require(
        apps.is_installed("modules.purchases"),
        "RG12",
        _("Purchases (module 18) is not installed: order the part outside Omni, then mark it received."),
    )
    po = purchase(
        entity_id=pr.entity_id,
        supplier=pr.supplier,
        actor=actor,
        origin=f"{M}.part:{pr.pk}",
        lines=[
            {
                "product": pr.product,
                "label": pr.product.name,
                "quantity": pr.quantity,
                "unit_price": pr.product.purchase_price,
            }
        ],
    )
    pr.status, pr.purchase_order_id = "ordered", getattr(po, "pk", None)
    pr.save(update_fields=["status", "purchase_order_id"])
    return {"purchase_order": pr.purchase_order_id}


def receive_part(pr: PartRequest, actor, data) -> dict:
    """F09 the part arrives: into stock, and the order resumes if nothing else is awaited."""
    require(pr.status in ("requested", "ordered"), "RG12", _("This request is closed."))
    stock_move(
        entity_id=pr.entity_id,
        product=pr.product,
        quantity=pr.quantity,
        kind="receipt",
        reference=f"{M}:{pr.order.number}",
        actor=actor,
    )
    pr.status = "received"
    pr.save(update_fields=["status"])
    o = pr.order
    if o.status == "waiting_parts" and not o.part_requests.filter(status__in=("requested", "ordered")).exists():
        from .workflows import order_flow

        order_flow.run(o, "resume", actor=actor)
    return {"status": "received"}


def send_sublet(s: Sublet, actor, data) -> dict:
    require(s.status == "requested", "RG13", _("Already sent."))
    s.status = "sent"
    s.save(update_fields=["status"])
    return {"status": "sent"}


def return_sublet(s: Sublet, actor, data) -> dict:
    """RG13 back from the subcontractor: re-invoiced at its price (or cost + P10 % margin)."""
    require(s.status in ("requested", "sent"), "RG13", _("This sublet is closed."))
    if not s.price:
        s.price = (s.cost * (1 + _d(_p("sublet.margin_percent", s.entity_id)) / 100)).quantize(Decimal("1"))
    line = RepairLine.objects.create(
        entity_id=s.entity_id,
        order=s.order,
        kind="sublet",
        description=s.description,
        quantity=Decimal("1"),
        unit_price=s.price,
        created_by=actor,
    )
    s.status, s.line = "returned", line
    s.save(update_fields=["status", "price", "line"])
    recompute(s.order)
    return {"status": "returned", "price": str(s.price)}


def quality_check(o: RepairOrder, actor, data) -> dict:
    """RG14 control by someone who did not work on the order; a failure sends the order back to work."""
    require(o.status == "done", "RG14", _("The work is not finished."))
    workers = set(TimeEntry.objects.filter(job__order=o).values_list("technician_id", flat=True))
    workers |= set(o.jobs.exclude(technician=None).values_list("technician_id", flat=True))
    if _p("qc.independent", o.entity_id):
        require(actor.pk not in workers, "RG14", _("The control must be done by someone who did not work on it."))
    result = "passed" if data.get("passed") in (True, "true", "on", "1", 1) else "failed"
    qc = QualityCheck.objects.create(
        entity_id=o.entity_id,
        order=o,
        checked_by=actor,
        at=timezone.now(),
        road_test_km=int(data.get("road_test_km") or 0),
        result=result,
        notes=data.get("notes") or "",
        created_by=actor,
    )
    if result == "failed":
        RepairOrder.objects.filter(pk=o.pk).update(
            status="in_progress", status_reason=data.get("notes") or _("Quality control failed.")
        )
    return {"quality_check": qc.pk, "result": result}


# ── SD06 Warranty, reminders ──────────────────────────────────────────────────────────────────


def validate_claim(c: WarrantyClaim) -> None:
    """RG16 a claim is possible only while the warranty runs, by date and mileage."""
    w = c.warranty
    require(w.start <= c.date <= w.end, "RG16", _("The warranty has expired."), "date")
    require(not w.km_limit or c.mileage <= w.km_limit, "RG16", _("The warranty mileage is exceeded."), "mileage")


def effect_accept_claim(c: WarrantyClaim, actor, data) -> None:
    """RG16 an accepted claim opens a free-of-charge order (source warranty)."""
    c.order = new_order(
        vehicle=c.warranty.vehicle,
        complaint=f"{_('Warranty')}: {c.description}",
        mileage=c.mileage,
        source="warranty",
        source_ref=f"{M}.claim:{c.pk}",
        actor=actor,
    )


def due_reminders(*, entity_id: int, today: dt.date | None = None) -> int:
    """RG17 (daily) a reminder per vehicle whose service falls due within P11 days or P12 km; never twice."""
    today = today or timezone.localdate()
    days, km = int(_p("reminder.lead_days", entity_id)), int(_p("reminder.lead_km", entity_id))
    n = 0
    for v in Vehicle.objects.filter(entity_id=entity_id, archived_at__isnull=True):
        by_date = v.next_service_date and v.next_service_date <= today + dt.timedelta(days=days)
        by_km = v.next_service_km and v.next_service_km - v.mileage <= km
        if not (by_date or by_km):
            continue
        if v.reminders.filter(
            status__in=("pending", "sent"), due_km=v.next_service_km, due_date=v.next_service_date
        ).exists():
            continue
        ServiceReminder.objects.create(
            entity_id=entity_id,
            vehicle=v,
            due_date=v.next_service_date,
            due_km=v.next_service_km,
            reason=_("Periodic service") + (f" ({v.service_plan})" if v.service_plan_id else ""),
        )
        n += 1
    return n


def send_reminder(r: ServiceReminder, actor, data) -> dict:
    """N05 the owner is told by email (module 5); the reminder is marked sent."""
    require(r.status == "pending", "RG17", _("Already sent."))
    emit("garage.service.due", payload(r, actor, vehicle=str(r.vehicle), customer=str(r.vehicle.customer)))
    r.status, r.sent_at = "sent", timezone.now()
    r.save(update_fields=["status", "sent_at"])
    return {"status": "sent"}


def service_due(*, entity_id: int, within_km: int = 1000) -> list[dict]:
    """R02 vehicles due for service (mileage or date) — for customer reminders."""
    today = timezone.localdate()
    out = []
    for v in Vehicle.objects.filter(entity_id=entity_id, archived_at__isnull=True):
        if (v.next_service_km and v.next_service_km - v.mileage <= within_km) or (
            v.next_service_date and v.next_service_date <= today
        ):
            out.append({"vehicle": str(v), "customer": str(v.customer), "next_km": v.next_service_km})
    return out


# ── SD07 Courtesy vehicles ────────────────────────────────────────────────────────────────────


def validate_loan(loan: CourtesyLoan) -> None:
    """RG15 one loan at a time per courtesy car, only for an open order."""
    require(loan.order.status in OPEN, "RG15", _("The order is closed."))
    require(loan.vehicle.is_active, "RG15", _("This courtesy vehicle is out of service."))
    busy = CourtesyLoan.objects.filter(vehicle=loan.vehicle, status="out").exclude(pk=loan.pk)
    require(not busy.exists(), "RG15", _("This courtesy vehicle is already lent."))
    if not loan.mileage_out:
        loan.mileage_out = loan.vehicle.mileage


def return_loan(loan: CourtesyLoan, actor, data) -> dict:
    """F16 return: mileage, fuel, damages; fuel and extra days are charged on the order (P14)."""
    require(loan.status == "out", "RG15", _("Already returned."))
    back = int(data.get("mileage_back") or loan.mileage_out)
    require(back >= loan.mileage_out, "RG15", _("Mileage below the departure mileage."))
    loan.back_at, loan.mileage_back = timezone.now(), back
    loan.fuel_back = int(data.get("fuel_back") or loan.fuel_out)
    loan.damages, loan.status = data.get("damages") or "", "returned"
    loan.save(update_fields=["back_at", "mileage_back", "fuel_back", "damages", "status"])
    type(loan.vehicle).objects.filter(pk=loan.vehicle_id).update(mileage=back)
    days = (loan.back_at.date() - loan.out_at.date()).days
    extra = max(0, days - int(_p("courtesy.free_days", loan.entity_id)))
    if extra and loan.order.status in WORK:
        RepairLine.objects.create(
            entity_id=loan.entity_id,
            order=loan.order,
            kind="sublet",
            description=_("Courtesy vehicle: %(n)s extra day(s)") % {"n": extra},
            quantity=Decimal(extra),
            unit_price=_d(_p("courtesy.day_price", loan.entity_id)),
            created_by=actor,
        )
        recompute(loan.order)
    return {"days": days, "charged_days": extra}


# ── Reports ───────────────────────────────────────────────────────────────────────────────────


def workshop_load(*, entity_id: int, day: dt.date | None = None) -> dict:
    """R03 load of the day: booked hours by bay against the opening hours (P13)."""
    day = day or timezone.localdate()
    hours = _d(_p("workshop.hours_per_day", entity_id))
    out = {}
    for b in Booking.objects.filter(entity_id=entity_id, start__date=day, status="booked").select_related("bay"):
        key = str(b.bay) if b.bay_id else _("No bay")
        out[key] = out.get(key, Decimal("0")) + b.hours
    return {
        "date": day.isoformat(),
        "capacity_per_bay": str(hours),
        "bays": [
            {"bay": k, "booked": str(v), "load": str((v / hours * 100).quantize(Decimal("1")) if hours else 0)}
            for k, v in out.items()
        ],
    }


def productivity(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R04 billed hours / clocked hours per technician (efficiency)."""
    from django.contrib.auth import get_user_model

    rows = []
    jobs = Job.objects.filter(entity_id=entity_id, status="done", order__date_in__range=(start, end))
    for tech_id in set(jobs.exclude(technician=None).values_list("technician_id", flat=True)):
        mine = jobs.filter(technician_id=tech_id)
        billed = mine.aggregate(h=Sum("standard_hours"))["h"] or Decimal("0")
        worked = mine.aggregate(h=Sum("worked_hours"))["h"] or Decimal("0")
        rows.append(
            {
                "technician": str(get_user_model().objects.get(pk=tech_id)),
                "billed": str(Decimal(billed).quantize(Decimal("0.01"))),
                "worked": str(Decimal(worked).quantize(Decimal("0.01"))),
                "efficiency": str((billed / worked * 100).quantize(Decimal("1")) if worked else ""),
            }
        )
    return rows


def operation_hint(op: Operation, actor=None, data=None) -> dict:
    """Price of an operation at its trade rate (for the counter)."""
    return {
        "hours": str(op.standard_hours),
        "price": str((op.standard_hours * op.rate.hourly_rate).quantize(Decimal("1"))),
    }


def daily(*, entity_id: int) -> dict:
    """Scheduled task (N05, RG17, RG08): reminders due, expired quotes."""
    expired = Quote.objects.filter(entity_id=entity_id, status="sent", valid_until__lt=timezone.localdate()).update(
        status="expired"
    )
    return {"reminders": due_reminders(entity_id=entity_id), "quotes_expired": expired}
