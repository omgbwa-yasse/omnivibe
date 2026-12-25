"""RG01 a claim holds the open insurer invoices of the hospital (origin hospital.*:insurer) up to a date, each
invoice in one claim only; RG02 draft → submitted → settled; RG03 at settlement each line is accepted in full by
default, a partial or nil acceptance needs a reason; the accepted amount is collected on the invoice, the rest stays
due (rejections list)."""

from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from modules.sales.models import SalesDocument
from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import collect

from .models import Claim, ClaimLine

NAME = "hospital_insurance_billing"
PERM = "hospital.bill_encounter"
OPEN = (SalesDocument.State.POSTED, SalesDocument.State.PARTIAL)


def pending(entity_id: int, insurer_id=None, until: dt.date | None = None):
    qs = (
        SalesDocument.objects.filter(
            entity_id=entity_id,
            kind="invoice",
            state__in=OPEN,
            origin__startswith="hospital.",
            origin__endswith=":insurer",
        )
        .exclude(pk__in=ClaimLine.objects.values("invoice_id"))
        .select_related("customer")
        .order_by("date", "id")
    )
    if insurer_id:
        qs = qs.filter(customer_id=insurer_id)
    if until:
        qs = qs.filter(date__lte=until)
    return qs


def pending_by_insurer(entity_id: int) -> list[dict]:
    rows: dict[int, dict] = {}
    for d in pending(entity_id):
        r = rows.setdefault(
            d.customer_id,
            {
                "insurer_id": d.customer_id,
                "insurer": str(d.customer),
                "count": 0,
                "amount": Decimal(0),
                "oldest": d.date.isoformat(),
            },
        )
        r["count"] += 1
        r["amount"] += d.balance
    return [r | {"amount": str(r["amount"])} for r in rows.values()]


def _number(entity_id: int, on: dt.date) -> str:
    prefix = f"BRD-{on:%Y%m}-"
    n = Claim.objects.filter(entity_id=entity_id, number__startswith=prefix).count() + 1
    return f"{prefix}{n:03d}"


@transaction.atomic
def create(*, actor, entity_id: int, insurer_id, until: dt.date | None = None) -> Claim:
    ensure_perm(actor, PERM, entity_id=entity_id)
    until = until or timezone.localdate()
    if not insurer_id:
        raise ValidationError({"insurer": ["Choisissez l'assureur."]})
    docs = list(pending(entity_id, insurer_id, until).select_for_update(of=("self",)))
    if not docs:
        raise ValidationError({"insurer": ["Aucune facture de cet assureur à mettre sur un bordereau."]})
    c = Claim.objects.create(
        entity_id=entity_id,
        insurer_id=insurer_id,
        until=until,
        created_by=actor,
        number=_number(entity_id, timezone.localdate()),
    )
    for d in docs:
        first = d.lines.first()
        ClaimLine.objects.create(claim=c, invoice=d, label=(first.label if first else d.number)[:255], amount=d.balance)
    c.total = c.lines.aggregate(t=Sum("amount"))["t"] or Decimal(0)
    c.save(update_fields=["total"])
    audit.log(
        actor=actor,
        action="hospital_insurance_billing.created",
        obj=c,
        entity_id=entity_id,
        data={"lines": len(docs), "total": str(c.total)},
    )
    return c


def submit(*, actor, claim: Claim) -> Claim:
    ensure_perm(actor, PERM, entity_id=claim.entity_id)
    if claim.state != Claim.State.DRAFT:
        raise ValidationError({"state": ["Ce bordereau est déjà envoyé."]})
    claim.state, claim.submitted_on = Claim.State.SUBMITTED, timezone.localdate()
    claim.save(update_fields=["state", "submitted_on"])
    audit.log(actor=actor, action="hospital_insurance_billing.submitted", obj=claim, entity_id=claim.entity_id)
    return claim


def _amount(v, line: ClaimLine) -> Decimal:
    if v in (None, ""):
        return line.amount
    try:
        a = Decimal(str(v))
    except InvalidOperation:
        raise ValidationError({"accepted": [f"Montant invalide pour {line.label}."]}) from None
    if a < 0 or a > line.amount:
        raise ValidationError({"accepted": [f"Le montant accepté doit être entre 0 et {line.amount}."]})
    return a


@transaction.atomic
def settle(*, actor, claim: Claim, decisions: dict | None = None, reference: str = "") -> Claim:
    ensure_perm(actor, PERM, entity_id=claim.entity_id)
    claim = Claim.objects.select_for_update().get(pk=claim.pk)
    if claim.state != Claim.State.SUBMITTED:
        raise ValidationError({"state": ["Envoyez le bordereau avant d'enregistrer son règlement."]})
    decisions = {str(k): v for k, v in (decisions or {}).items()}
    method = str(get_setting(NAME, "payment_method", entity=claim.entity_id) or "transfer")
    total = Decimal(0)
    for ln in claim.lines.select_related("invoice"):
        d = decisions.get(str(ln.pk)) or {}
        ln.accepted, ln.reason = _amount(d.get("accepted"), ln), str(d.get("reason") or "").strip()
        if ln.accepted < ln.amount and not ln.reason:
            raise ValidationError({"reason": [f"Indiquez le motif du rejet : {ln.label}."]})
        ln.save(update_fields=["accepted", "reason"])
        if ln.accepted:
            collect(ln.invoice, amount=ln.accepted, actor=actor, method=method, reference=reference or claim.number)
        total += ln.accepted
    claim.accepted, claim.state, claim.settled_on = total, Claim.State.SETTLED, timezone.localdate()
    claim.reference = reference.strip()
    claim.save(update_fields=["accepted", "state", "settled_on", "reference"])
    audit.log(
        actor=actor,
        action="hospital_insurance_billing.settled",
        obj=claim,
        entity_id=claim.entity_id,
        data={"accepted": str(total), "rejected": str(claim.total - total)},
    )
    return claim


def row(c: Claim) -> dict:
    return {
        "id": c.pk,
        "number": c.number,
        "insurer": str(c.insurer),
        "until": c.until.isoformat(),
        "state": c.state,
        "state_label": c.get_state_display(),
        "total": str(c.total),
        "accepted": str(c.accepted),
        "rejected": str(c.total - c.accepted) if c.state == Claim.State.SETTLED else "0",
        "submitted_on": c.submitted_on.isoformat() if c.submitted_on else None,
        "settled_on": c.settled_on.isoformat() if c.settled_on else None,
        "reference": c.reference,
    }


def detail(c: Claim) -> dict:
    return row(c) | {
        "lines": [
            {
                "id": ln.pk,
                "invoice": ln.invoice.number,
                "date": ln.invoice.date.isoformat(),
                "label": ln.label,
                "amount": str(ln.amount),
                "accepted": str(ln.accepted) if ln.accepted is not None else None,
                "reason": ln.reason,
            }
            for ln in c.lines.select_related("invoice").order_by("id")
        ]
    }


def rejections(entity_id: int) -> list[dict]:
    qs = (
        ClaimLine.objects.filter(claim__entity_id=entity_id, claim__state=Claim.State.SETTLED)
        .exclude(reason="")
        .select_related("claim", "invoice")
        .order_by("-claim__settled_on")
    )
    return [
        {
            "claim": ln.claim.number,
            "invoice": ln.invoice.number,
            "label": ln.label,
            "amount": str(ln.amount),
            "accepted": str(ln.accepted),
            "reason": ln.reason,
            "balance": str(ln.invoice.balance),
        }
        for ln in qs[:100]
    ]


def export_csv(c: Claim) -> str:
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["Bordereau", c.number, "Assureur", str(c.insurer), "Jusqu'au", c.until.isoformat()])
    w.writerow(["Facture", "Date", "Libellé", "Montant", "Accepté", "Motif"])
    for ln in detail(c)["lines"]:
        w.writerow([ln["invoice"], ln["date"], ln["label"], ln["amount"], ln["accepted"] or "", ln["reason"]])
    w.writerow(["", "", "Total", str(c.total), str(c.accepted) if c.state == "settled" else "", ""])
    return "\ufeff" + out.getvalue()
