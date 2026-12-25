"""Sales and purchases → accounting. Public interfaces only: accounting.services.post_entry / reverse_entry.

RG01 customer invoice (sales journal): debit receivable = total, credit revenue per line (goods or services by the
product kind, services when no product), credit VAT collected = tax. RG02 credit note: the reverse, split between
revenue and VAT in the proportions of the invoice it credits. RG03 cancelled posted document: its entry is
reversed. RG04 supplier reception (purchases journal): debit purchases (goods or services) = value received since
the last posting at the order price, credit payable; the purchases module carries no VAT, so none is posted (the
supplier invoice settles it). RG05 accounts: setting of the add-on, else the entity's country pack. RG06 idempotent
(source, source_ref); a failure (closed period, missing account…) is kept with its reason and retried; it never
blocks the sale or the purchase."""
from __future__ import annotations

import logging
from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils.translation import gettext as _

from modules.accounting import services as acc
from modules.accounting.models import Journal, JournalEntry
from modules.purchases.models import PurchaseOrder
from modules.sales.models import SalesDocument
from omni.core.activation import is_enabled
from omni.core.packs import finance_data
from omni.core.settings import get_setting

from .models import Posting

NAME = "accounting_sales_purchases"
ZERO = Decimal("0")
CENT = Decimal("0.01")
logger = logging.getLogger("omni.accounting_sales_purchases")


def account(entity_id: int, key: str) -> str:
    """RG05."""
    v = (get_setting(NAME, key, entity=entity_id) or "").strip()
    if not v:
        data = finance_data(entity_id)
        v = getattr(data, "SETTINGS", {}).get(NAME, {}).get(key, "") if data else ""
    if not v:
        raise ValidationError({"account": [f"Compte « {key} » non défini (réglage de l'add-on ou pack pays)."]})
    return v


def journal(entity_id: int, kind: str) -> Journal:
    j = Journal.objects.filter(ledger=acc.primary_ledger(entity_id), kind=kind, is_active=True).order_by("code").first()
    if j is None:
        raise ValidationError({"journal": [f"Aucun journal actif de type « {kind} »."]})
    return j


def _revenue_split(doc: SalesDocument) -> dict[str, Decimal]:
    out: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for ln in doc.lines.select_related("product"):
        key = "revenue_goods" if ln.product and ln.product.kind == "product" else "revenue_services"
        out[account(doc.entity_id, key)] += ln.subtotal
    return dict(out)


def _partner(doc) -> tuple[str, str]:
    """Third party of the receivable or payable line; a walk-in sale goes to a generic partner (RG05 of accounting)."""
    c = getattr(doc, "customer", None) or getattr(doc, "supplier", None)
    if c:
        return str(c.pk), c.name[:150]
    return ("divers", str(_("Client divers")) if isinstance(doc, SalesDocument) else str(_("Fournisseur divers")))


def invoice_lines(doc: SalesDocument) -> list[acc.LineIn]:
    """RG01 / RG02 (sign = -1 for a credit note)."""
    e, ref, name = doc.entity_id, *_partner(doc)
    label = f"{doc.number} {name}".strip()[:200]
    if doc.kind == "credit_note":
        base = doc.source
        total = doc.total
        if base is not None and base.total:
            split = _revenue_split(base)
            untaxed = (total * base.untaxed / base.total).quantize(CENT)
            tax = total - untaxed
            shares, left = {}, untaxed
            items = sorted(split.items(), key=lambda kv: kv[1])
            for i, (a, v) in enumerate(items):
                shares[a] = left if i == len(items) - 1 else (untaxed * v / base.untaxed).quantize(CENT)
                left -= shares[a] if i < len(items) - 1 else ZERO
        else:
            shares, tax = {account(e, "revenue_services"): total}, ZERO
        lines = [acc.LineIn(account=a, debit=v, label=label) for a, v in shares.items() if v]
        if tax:
            lines.append(acc.LineIn(account=account(e, "vat_collected"), debit=tax, label=label))
        lines.append(acc.LineIn(account=account(e, "receivable"), credit=total, label=label, partner_ref=ref,
                                partner_name=name))
        return lines
    lines = [acc.LineIn(account=account(e, "receivable"), debit=doc.total, label=label, partner_ref=ref,
                        partner_name=name, due_date=doc.due_date)]
    lines += [acc.LineIn(account=a, credit=v, label=label) for a, v in _revenue_split(doc).items() if v]
    if doc.tax:
        lines.append(acc.LineIn(account=account(e, "vat_collected"), credit=doc.tax, label=label,
                                tax_base=doc.untaxed))
    return lines


def _run(*, entity_id: int, source: str, object_id, ref: str, kind: str, label: str, amount: Decimal,
         build) -> Posting:
    row, _created = Posting.objects.get_or_create(
        entity_id=entity_id, source=source, ref=ref,
        defaults={"object_id": str(object_id), "kind": kind, "label": label[:200], "amount": amount})
    if row.state == "done":
        return row
    row.attempts += 1
    try:
        with transaction.atomic():
            row.entry = build()
        row.state, row.error = "done", ""
    except Exception as e:                                    # noqa: BLE001 — RG06: traced, retried, never blocking
        row.state = "failed"
        row.error = (" ".join(getattr(e, "messages", [])) or str(e))[:300]
        logger.warning("accounting_sales_purchases %s:%s: %s", source, ref, row.error)
    row.save()
    return row


def post_sales(doc: SalesDocument) -> Posting:
    j_kind = Journal.Kind.SALE
    return _run(entity_id=doc.entity_id, source="sales", object_id=doc.pk, ref=str(doc.pk), kind=doc.kind,
                label=f"{doc.number} {_partner(doc)[1]}", amount=doc.total,
                build=lambda: acc.post_entry(actor=None, entity_id=doc.entity_id,
                                             journal_code=journal(doc.entity_id, j_kind).code, date=doc.date,
                                             label=f"{doc.number} {_partner(doc)[1]}".strip()[:200] or "—",
                                             lines=invoice_lines(doc), reference=doc.number, currency=doc.currency,
                                             source="sales", source_ref=str(doc.pk)))


def reverse_sales(doc: SalesDocument) -> Posting | None:
    """RG03."""
    entry = JournalEntry.objects.filter(source="sales", source_ref=str(doc.pk), reversal_of__isnull=True).first()
    if entry is None:
        Posting.objects.filter(source="sales", ref=str(doc.pk), state="failed").delete()   # nothing to undo
        return None
    return _run(entity_id=doc.entity_id, source="sales", object_id=doc.pk, ref=f"{doc.pk}:cancel", kind="cancel",
                label=f"Annulation {doc.number}", amount=doc.total,
                build=lambda: acc.reverse_entry(actor=None, entry=entry, label=f"Annulation {doc.number}"[:200]))


def received_value(po: PurchaseOrder) -> dict[str, Decimal]:
    out: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for ln in po.lines.select_related("product"):
        key = "purchases_goods" if ln.product and ln.product.kind == "product" else "purchases_services"
        out[key] += (ln.received * ln.unit_price).quantize(CENT)
    return dict(out)


def post_reception(po: PurchaseOrder) -> Posting | None:
    """RG04 — only what was received since the last posting."""
    value = received_value(po)
    total = sum(value.values(), ZERO)
    done = Posting.objects.filter(source="purchases", object_id=str(po.pk), state="done").aggregate(
        s=Sum("amount"))["s"] or ZERO
    delta = total - done
    if delta <= ZERO:
        return None
    ref, name = _partner(po)
    label = f"Réception {po.number} {name}".strip()[:200]
    e = po.entity_id
    prev = {k: ZERO for k in value}
    # earlier postings are split goods / services in their entries; post the delta per kind in proportion
    if done:
        for p in Posting.objects.filter(source="purchases", object_id=str(po.pk), state="done").select_related("entry"):
            for ln in p.entry.lines.select_related("account") if p.entry else []:
                for k in value:
                    if ln.account.code == account(e, k):
                        prev[k] += ln.debit

    def build():
        lines = [acc.LineIn(account=account(e, k), debit=v - prev[k], label=label)
                 for k, v in value.items() if v - prev[k] > ZERO]
        lines.append(acc.LineIn(account=account(e, "payable"), credit=delta, label=label, partner_ref=ref,
                                partner_name=name))
        from django.utils import timezone

        return acc.post_entry(actor=None, entity_id=e, journal_code=journal(e, Journal.Kind.PURCHASE).code,
                              date=timezone.localdate(), label=label or "—", lines=lines, reference=po.number,
                              currency=po.currency, source="purchases", source_ref=f"{po.pk}:{total}")

    return _run(entity_id=e, source="purchases", object_id=po.pk, ref=f"{po.pk}:{total}", kind="reception",
                label=label, amount=delta, build=build)


def on_event(event: str, payload: dict) -> None:
    entity_id = payload.get("entity_id")
    if not entity_id or not is_enabled(NAME, entity_id):
        return
    if event == "purchase.received":
        po = PurchaseOrder.objects.filter(pk=payload.get("id")).first()
        if po:
            post_reception(po)
        return
    doc = SalesDocument.objects.filter(pk=payload.get("id")).select_related("source").first()
    if doc is None:
        return
    if event == "invoice.cancelled":
        reverse_sales(doc)
    else:
        post_sales(doc)


def retry_failed(entity_id: int | None = None) -> int:
    qs = Posting.objects.filter(state="failed")
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    n = 0
    for row in list(qs):
        if row.source == "purchases":
            po = PurchaseOrder.objects.filter(pk=row.object_id).first()
            row.delete()                                 # recomputed from what is received now
            res = post_reception(po) if po else None
        else:
            doc = SalesDocument.objects.filter(pk=row.object_id).select_related("source").first()
            res = (reverse_sales(doc) if row.kind == "cancel" else post_sales(doc)) if doc else None
        n += bool(res and res.state == "done")
    return n
