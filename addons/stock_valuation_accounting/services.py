"""Add-on stock_valuation_accounting: RG01 in → Dr stock / Cr variation, out → reverse; RG02 transfers not posted;
RG03 idempotent per move; RG04 a failure is traced (blocked) and retried."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.accounting import services as acc
from modules.stock.models import StockMove
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import Posting

NAME = "stock_valuation_accounting"
IN = {"receipt", "production", "return"}
OUT = {"issue", "loss", "consumption"}


def direction(m: StockMove) -> int:
    if m.kind in IN or (m.kind == "adjustment" and m.destination_id and not m.source_id):
        return 1
    if m.kind in OUT or (m.kind == "adjustment" and m.source_id and not m.destination_id):
        return -1
    return 0


def post(m: StockMove) -> Posting | None:
    sign = direction(m)
    amount = (m.quantity * m.unit_cost).quantize(Decimal("0.01"))
    if not sign or amount <= 0:
        return None
    eid = m.entity_id
    stock = str(get_setting(NAME, "stock_account", entity=eid) or "31")
    var = str(get_setting(NAME, "variation_account", entity=eid) or "6031")
    dr, cr = (stock, var) if sign > 0 else (var, stock)
    posting, _ = Posting.objects.get_or_create(move=m, defaults={"entity_id": eid})
    posting.amount = amount
    try:
        with transaction.atomic():
            entry = acc.post_entry(
                actor=None,
                entity_id=eid,
                journal_code=str(get_setting(NAME, "journal", entity=eid) or "OD"),
                date=timezone.localtime(m.date).date(),
                label=f"Stock {m.get_kind_display()} {m.product}"[:200],
                reference=m.reference[:60],
                source="stock",
                source_ref=str(m.pk),
                lines=[acc.LineIn(dr, debit=amount), acc.LineIn(cr, credit=amount)],
            )
    except ValidationError as e:
        posting.state, posting.error = "blocked", "; ".join(e.messages)[:255]
    else:
        posting.state, posting.error, posting.entry_id, posting.entry_number = "posted", "", str(entry.pk), entry.number
    posting.save()
    return posting


def on_moved(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid):
        return
    m = StockMove.objects.filter(pk=payload.get("id")).select_related("product").first()
    if m is not None:
        post(m)


def retry(entity_id: int) -> int:
    done = 0
    for p in Posting.objects.filter(entity_id=entity_id, state="blocked").select_related("move__product"):
        done += post(p.move).state == "posted"
    return done


def summary(entity_id: int) -> dict:
    qs = Posting.objects.filter(entity_id=entity_id).select_related("move__product")
    items = [
        {
            "id": p.pk,
            "date": p.move.date.isoformat(),
            "kind": p.move.get_kind_display(), "kind_code": p.move.kind,
            "product": str(p.move.product),
            "quantity": str(p.move.quantity),
            "unit_cost": str(p.move.unit_cost),
            "amount": str(p.amount),
            "sign": direction(p.move),
            "state": p.state,
            "entry": p.entry_number,
            "error": p.error,
        }
        for p in qs[:200]
    ]
    from modules.stock.models import Quant

    value = sum((q.quantity * q.average_cost for q in Quant.objects.filter(entity_id=entity_id)), Decimal("0"))
    return {
        "items": items,
        "blocked": qs.filter(state="blocked").count(),
        "stock_value": str(value.quantize(Decimal("1"))),
    }
