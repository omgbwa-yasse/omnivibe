"""Sales → stock. Public interfaces only: stock.services.move / available / default_warehouse.

RG01 a posted invoice issues its stocked products (product.kind = product) from the warehouse P02 (main one when
empty), one move per line, reference = invoice number. RG02 all lines or none: a shortage (stock RG03, negative
stock refused) keeps the invoice posted and the issue « failed », retried later; it never blocks the sale.
RG03 cancelling a posted invoice returns what was issued. RG04 idempotent: one issue and one return per document.
RG05 a credit note is financial and moves nothing. RG06 availability of a draft is shown line by line."""
from __future__ import annotations

import logging
from decimal import Decimal

from django.db import transaction

from modules.sales.models import SalesDocument
from modules.stock import services as stock
from modules.stock.models import StockMove, Warehouse
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import StockIssue

NAME = "sales_stock"
logger = logging.getLogger("omni.sales_stock")


def warehouse(entity) -> Warehouse:
    code = (get_setting(NAME, "warehouse_code", entity=entity) or "").strip()
    if code:
        wh = Warehouse.objects.filter(entity=entity, code=code).first()
        if wh is not None:
            return wh
    return stock.default_warehouse(entity)


# Modules that move the stock themselves before invoicing (POS checkout, field intervention closing).
STOCK_MOVED_BY = ("pos:", "field_service:")


def _stocked(doc: SalesDocument):
    return [ln for ln in doc.lines.select_related("product") if ln.product and ln.product.kind == "product"
            and ln.quantity > 0]


def availability(doc: SalesDocument) -> list[dict]:
    """RG06 — per stocked line: wanted, available in the warehouse, shortage."""
    wh, out, wanted = warehouse(doc.entity), [], {}
    for ln in _stocked(doc):
        wanted[ln.product_id] = wanted.get(ln.product_id, Decimal(0)) + ln.quantity
    for ln in _stocked(doc):
        have = stock.available(ln.product, wh)
        out.append({"line_id": ln.pk, "product": ln.product.name, "quantity": str(ln.quantity),
                    "available": str(have), "short": have < wanted[ln.product_id]})
    return out


def issue(doc: SalesDocument) -> StockIssue:
    """RG01 / RG02 / RG04."""
    row, _created = StockIssue.objects.get_or_create(entity_id=doc.entity_id, document=doc, kind="issue",
                                                     defaults={"state": "failed"})
    if row.state == "done" or row.state == "skipped":
        return row
    if (doc.origin or "").startswith(STOCK_MOVED_BY):                         # RG07: stock already moved
        row.state, row.error = "skipped", f"Stock déjà sorti par {doc.origin.split(':')[0]}"
        row.save(update_fields=["state", "error", "updated_at"])
        return row
    lines = _stocked(doc)
    row.attempts += 1
    if not lines:
        row.state, row.error = "skipped", ""
        row.save()
        return row
    wh = warehouse(doc.entity)
    try:
        with transaction.atomic():
            for ln in lines:
                stock.move(entity=doc.entity, product=ln.product, quantity=ln.quantity, kind="issue", source=wh,
                           reference=doc.number, reason=f"sales:{doc.pk}")
        row.state, row.moves, row.error = "done", len(lines), ""
    except Exception as e:                                  # noqa: BLE001 — the sale stands, the issue waits
        row.state, row.error = "failed", str(e)[:300]
        logger.warning("sales_stock: invoice %s not issued: %s", doc.pk, e)
    row.save()
    return row


def give_back(doc: SalesDocument) -> StockIssue | None:
    """RG03 — return exactly the moves of the issue (same warehouse, same quantities)."""
    done = StockIssue.objects.filter(document=doc, kind="issue", state="done").first()
    if done is None:
        StockIssue.objects.filter(document=doc, kind="issue").exclude(state="done").update(state="skipped",
                                                                                            error="")
        return None
    row, _created = StockIssue.objects.get_or_create(entity_id=doc.entity_id, document=doc, kind="return",
                                                     defaults={"state": "failed"})
    if row.state == "done":
        return row
    moves = StockMove.objects.filter(entity_id=doc.entity_id, kind="issue", reason=f"sales:{doc.pk}")
    with transaction.atomic():
        for m in moves:
            stock.move(entity=doc.entity, product=m.product, quantity=m.quantity, kind="return",
                       destination=m.source, unit_cost=m.unit_cost, reference=doc.number,
                       reason=f"sales-cancel:{doc.pk}")
    row.state, row.moves, row.error = "done", moves.count(), ""
    row.attempts += 1
    row.save()
    return row


def _doc(payload: dict) -> SalesDocument | None:
    if not payload.get("entity_id") or not is_enabled(NAME, payload["entity_id"]):
        return None
    return SalesDocument.objects.filter(pk=payload.get("id")).select_related("entity").first()


def on_invoice_posted(event: str, payload: dict) -> None:
    doc = _doc(payload)
    if doc and doc.kind == "invoice" and get_setting(NAME, "issue_on_invoice", entity=doc.entity):   # RG05
        issue(doc)


def on_invoice_cancelled(event: str, payload: dict) -> None:
    doc = _doc(payload)
    if doc and doc.kind == "invoice":
        try:
            give_back(doc)
        except Exception as e:                              # noqa: BLE001
            logger.warning("sales_stock: invoice %s not returned: %s", doc.pk, e)


def retry_failed(entity_id: int | None = None) -> int:
    qs = StockIssue.objects.filter(kind="issue", state="failed", document__state__in=("posted", "partial", "paid"))
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    return sum(1 for row in qs.select_related("document") if issue(row.document).state == "done")
