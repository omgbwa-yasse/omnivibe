"""RG01 confirming an order commits its amount per budget line (account P01 goods / P02 services), in the same
transaction (pre_save signal: a refusal cancels the confirmation); RG02 in « block » mode an overrun refuses the
order, in « warn » mode the commitment is flagged; an amount without a budget line is left free; RG03 a fully
received order consumes its commitments, a cancelled one releases them."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from django.utils import timezone

from modules.budgets import services as bud
from modules.budgets.models import Commitment
from modules.purchases.models import PurchaseOrder
from omni.core.activation import is_enabled
from omni.core.settings import get_setting
from omni.sector import RuleError

NAME = "budgets_purchases"
SOURCE = "purchases"
S = PurchaseOrder.State


def account_of(line, entity_id: int) -> str:
    key = "goods_account" if line.product_id and line.product.kind == "product" else "services_account"
    return str(get_setting(NAME, key, entity=entity_id) or ("601" if key == "goods_account" else "605"))


def split(po: PurchaseOrder) -> dict[str, Decimal]:
    out: dict[str, Decimal] = defaultdict(Decimal)
    for ln in po.lines.select_related("product"):
        out[account_of(ln, po.entity_id)] += (ln.quantity * ln.unit_price).quantize(Decimal("0.01"))
    return dict(out)


def check(po: PurchaseOrder) -> list[dict]:
    on = po.date or timezone.localdate()
    rows = []
    for acct, amount in split(po).items():
        r = bud.check_available(po.entity_id, acct, amount, on)
        rows.append({"account": acct, "amount": str(amount), **r})
    return rows


def commitments(po: PurchaseOrder):
    return Commitment.objects.filter(entity_id=po.entity_id, source=SOURCE, source_ref__startswith=f"{po.pk}:")


def _commit(po: PurchaseOrder) -> None:
    on = po.date or timezone.localdate()
    for acct, amount in split(po).items():
        if amount <= 0:
            continue
        line = bud.line_for(po.entity_id, acct, on)
        if line is None:
            continue  # no budget line: the expense is not controlled
        try:
            bud.commit(
                actor=None,
                line=line,
                amount=amount,
                date=on,
                label=f"Bon de commande {po.number or po.pk}",
                reference=po.number,
                supplier=str(po.supplier),
                source=SOURCE,
                source_ref=f"{po.pk}:{acct}",
            )
        except Exception as e:  # budget refusal → the order stays a draft
            msg = " ".join(getattr(e, "messages", [str(e)]))
            raise RuleError("RG02", f"Budget insuffisant ({line.code}) : {msg}") from None


def _close(po: PurchaseOrder, consume: bool) -> None:
    for c in commitments(po).filter(state=Commitment.State.OPEN):
        if consume:
            bud.consume(actor=None, commitment=c)
        else:
            bud.release(actor=None, commitment=c, reason=f"Bon de commande {po.number or po.pk} annulé")


def on_order_save(sender, instance: PurchaseOrder, **kwargs) -> None:
    if not instance.pk or not is_enabled(NAME, instance.entity_id):
        return
    before = PurchaseOrder.objects.filter(pk=instance.pk).values_list("state", flat=True).first()
    if before == instance.state:
        return
    if instance.state == S.CONFIRMED and before == S.DRAFT:
        _commit(instance)
    elif instance.state == S.RECEIVED:
        _close(instance, consume=True)
    elif instance.state == S.CANCELLED:
        _close(instance, consume=False)


def rows(entity_id: int) -> list[dict]:
    qs = Commitment.objects.filter(entity_id=entity_id, source=SOURCE).select_related("line").order_by("-date")[:200]
    return [
        {
            "id": str(c.pk),
            "date": c.date.isoformat(),
            "label": c.label,
            "supplier": c.supplier,
            "line": f"{c.line.code} {c.line.label}",
            "amount": str(c.amount),
            "state": c.state,
            "state_label": c.get_state_display(),
            "over": c.over_budget,
        }
        for c in qs
    ]
