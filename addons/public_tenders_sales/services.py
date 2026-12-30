"""Invoices of public contracts (148 → 17). RG01: one invoice per statement; RG02: the retention after acceptance."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils.translation import gettext as _

from modules.public_tenders import services as tenders
from modules.public_tenders.models import Contract, Statement
from modules.sales.models import SalesDocument
from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied, has_perm
from omni.vertical import bill, require

ADDON = "public_tenders_sales"


def _bill(c: Contract, amount: Decimal, label: str, origin: str, actor) -> dict:
    require(is_enabled(ADDON, c.entity_id), "RG01", _("This application is not enabled."))
    if not has_perm(actor, "sales.manage", entity_id=c.entity_id):
        raise PermissionDenied("sales.manage")
    Contract.objects.select_for_update().get(pk=c.pk)
    doc = SalesDocument.objects.filter(entity_id=c.entity_id, kind="invoice", origin=origin).exclude(
        state="cancelled").first()
    if doc is None:
        require(c.buyer.contact is not None, "RG01", _("Give the buyer a contact first: it is the customer."))
        require(amount > 0, "RG01", _("Nothing to invoice."))
        rate = c.bid.tax_rate if c.bid else Decimal(str(tenders.setting("pricing.tax_rate", c.entity_id)))
        net = (amount / (1 + rate / 100)).quantize(Decimal("0.01"), ROUND_HALF_UP)
        doc = bill(entity_id=c.entity_id, customer=c.buyer.contact, origin=origin, actor=actor,
                   lines=[{"label": label[:200], "quantity": 1, "unit_price": net, "tax_rate": rate}])
    return {"open": f"/apps/sales/sales-documents/{doc.pk}"}


@transaction.atomic
def invoice(x: Statement, actor, data=None) -> dict:
    require(x.status in ("approved", "paid"), "RG01", _("Only an approved statement is invoiced."))
    c = x.contract
    label = (_("Advance") if x.is_advance else _("Work done until %(d)s") % {"d": f"{x.period_end:%d/%m/%Y}"})
    return _bill(c, x.net, f"{c.reference or c.number} · {x.number} · {label}", f"public_tenders.statement:{x.pk}",
                 actor)


@transaction.atomic
def invoice_retention(c: Contract, actor, data=None) -> dict:
    require(c.status == "closed", "RG02", _("The retention is claimed after the final acceptance."))
    return _bill(c, tenders.retained(c), f"{c.reference or c.number} · " + _("Release of the retention"),
                 f"public_tenders.retention:{c.pk}", actor)
