"""RG01 amount due = employee withholdings + employer contributions (I: and E: columns, never the bases);
RG02 a declaration is filed before it is paid; RG03 late = past due and not paid; RG04 annual summary per employee."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.payroll import permissions as P
from modules.payroll.models import Declaration
from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import Filing

NAME = "payroll_cm_declarations"


def amount_due(d: Declaration) -> Decimal:
    return sum((Decimal(v or 0) for c, v in d.totals.items() if c[:2] in ("I:", "E:")), Decimal("0"))


def ensure(d: Declaration) -> Filing:
    f, created = Filing.objects.get_or_create(
        declaration=d, defaults={"entity_id": d.entity_id, "amount_due": amount_due(d)}
    )
    if not created and f.state == Filing.State.TO_FILE and f.amount_due != amount_due(d):
        f.amount_due = amount_due(d)
        f.save(update_fields=["amount_due", "updated_at"])
    return f


def _date(v, field: str) -> dt.date:
    if not v:
        return timezone.localdate()
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        raise ValidationError({field: ["Date invalide (AAAA-MM-JJ)."]}) from None


@transaction.atomic
def file(*, actor, declaration: Declaration, reference: str, filed_on=None) -> Filing:
    ensure_perm(actor, P.CLOSE, entity_id=declaration.entity_id)
    f = ensure(declaration)
    if f.state != Filing.State.TO_FILE:
        raise ValidationError({"state": ["Cette déclaration est déjà déposée."]})
    if not (reference or "").strip():
        raise ValidationError({"reference": ["Indiquez le numéro de dépôt."]})
    f.reference, f.filed_on, f.filed_by, f.state = (
        reference.strip(),
        _date(filed_on, "filed_on"),
        actor,
        Filing.State.FILED,
    )
    f.save()
    declaration.filed_at = timezone.now()
    declaration.save(update_fields=["filed_at", "updated_at"])
    audit.log(
        actor=actor,
        action="payroll_cm_declarations.filed",
        obj=declaration,
        entity_id=declaration.entity_id,
        data={"reference": f.reference},
    )
    return f


@transaction.atomic
def pay(*, actor, declaration: Declaration, amount, receipt: str, paid_on=None) -> Filing:
    ensure_perm(actor, P.CLOSE, entity_id=declaration.entity_id)
    f = ensure(declaration)
    if f.state != Filing.State.FILED:
        raise ValidationError({"state": ["Déposez la déclaration avant d'enregistrer son paiement."]})
    try:
        value = Decimal(str(amount or f.amount_due))
    except InvalidOperation:
        raise ValidationError({"amount": ["Montant invalide."]}) from None
    if value <= 0:
        raise ValidationError({"amount": ["Le montant doit être positif."]})
    if not (receipt or "").strip():
        raise ValidationError({"receipt": ["Indiquez le numéro de quittance."]})
    f.paid_amount, f.receipt, f.paid_on, f.paid_by = value, receipt.strip(), _date(paid_on, "paid_on"), actor
    f.state = Filing.State.PAID
    f.save()
    audit.log(
        actor=actor,
        action="payroll_cm_declarations.paid",
        obj=declaration,
        entity_id=declaration.entity_id,
        data={"amount": str(value), "receipt": f.receipt, "gap": str(value - f.amount_due)},
    )
    return f


def row(f: Filing, today: dt.date, warn: int) -> dict:
    d = f.declaration
    late = f.state != Filing.State.PAID and d.due_on < today
    soon = not late and f.state != Filing.State.PAID and (d.due_on - today).days <= warn
    return {
        "id": str(d.pk),
        "type": d.declaration_type.code,
        "name": d.declaration_type.name,
        "period": str(d.period),
        "due_on": d.due_on.isoformat(),
        "state": f.state,
        "state_label": f.get_state_display(),
        "amount_due": str(f.amount_due),
        "reference": f.reference,
        "filed_on": f.filed_on.isoformat() if f.filed_on else None,
        "paid_amount": str(f.paid_amount) if f.paid_amount is not None else None,
        "receipt": f.receipt,
        "paid_on": f.paid_on.isoformat() if f.paid_on else None,
        "late": late,
        "soon": soon,
        "employees": len(d.rows),
    }


def board(entity_id: int, year: int) -> dict:
    today = timezone.localdate()
    warn = int(get_setting(NAME, "warn_days", entity=entity_id) or 5)
    decls = (
        Declaration.objects.filter(entity_id=entity_id, period__starts_on__year=year)
        .select_related("declaration_type", "period")
        .order_by("-due_on")
    )
    rows = [row(ensure(d), today, warn) for d in decls]
    return {
        "year": year,
        "items": rows,
        "late": sum(r["late"] for r in rows),
        "due": str(sum((Decimal(r["amount_due"]) for r in rows if r["state"] != "paid"), Decimal("0"))),
        "paid": str(sum((Decimal(r["paid_amount"] or 0) for r in rows), Decimal("0"))),
    }


def annual(entity_id: int, year: int, code: str = "DIPE") -> dict:
    """RG04 — sums of every column per employee over the year's frozen declarations."""
    decls = Declaration.objects.filter(
        entity_id=entity_id, period__starts_on__year=year, declaration_type__code=code
    ).order_by("period__starts_on")
    columns: list[str] = []
    people: dict[str, dict] = {}
    for d in decls:
        columns += [c for c in d.columns if c not in columns]
        for r in d.rows:
            p = people.setdefault(
                r["number"],
                {"number": r["number"], "name": r["name"], "social_number": r.get("social_number", ""), "months": 0},
            )
            p["months"] += 1
            for c in d.columns:
                p[c] = str(Decimal(p.get(c, "0")) + Decimal(r.get(c) or 0))
    rows = sorted(people.values(), key=lambda p: p["name"])
    for p in rows:
        for c in columns:
            p.setdefault(c, "0")
    totals = {c: str(sum((Decimal(p[c]) for p in rows), Decimal("0"))) for c in columns}
    return {"year": year, "code": code, "months": decls.count(), "columns": columns, "rows": rows, "totals": totals}
