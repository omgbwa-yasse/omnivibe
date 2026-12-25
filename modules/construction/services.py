"""Rules of module 62 (RG01–RG10): bills of quantities, progress statements, retention, advance,
subcontracts, materials. Invoicing via module 17, materials via modules 18 and 19."""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import BusinessRuleError, add_months, assign_number, bill, purchase, require, stock_move

from .models import Estimate, EstimateLine, MaterialIssue, ProgressStatement, Site, StatementLine, Subcontract

M = "construction"
CENT = Decimal("0.01")
ZERO = Decimal("0")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def q(v) -> Decimal:
    return Decimal(v).quantize(CENT, ROUND_HALF_UP)


def line_amount(quantity, unit_price) -> Decimal:
    """RG01 amount = quantity × unit price."""
    return q(Decimal(quantity) * Decimal(unit_price))


def recompute_estimate(est: Estimate) -> None:
    est.total = est.lines.aggregate(s=Sum("amount"))["s"] or ZERO
    Estimate.objects.filter(pk=est.pk).update(total=est.total)


def validate_line(line: EstimateLine) -> None:
    """RG02 the lines of a sent or accepted estimate are frozen."""
    require(line.estimate.status == "draft", "RG02", _("Only a draft estimate can be changed."))


def guard_send(est: Estimate, actor, data) -> None:
    require(est.lines.exists(), "RG01", _("The estimate has no line."))


def effect_accept(est: Estimate, actor, data) -> None:
    """RG03 contract amount = Σ accepted estimates (amendments add up)."""
    site = est.site
    total = (site.estimates.filter(status="accepted").exclude(pk=est.pk).aggregate(s=Sum("total"))["s"] or ZERO)
    Site.objects.filter(pk=site.pk).update(contract_amount=total + est.total)


def guard_start(site: Site, actor, data) -> None:
    require(site.estimates.filter(status="accepted").exists(), "RG03",
            _("The site starts once an estimate is accepted."))


def effect_receive(site: Site, actor, data) -> None:
    """RG09 provisional acceptance starts the guarantee period (P03 months)."""
    site.received_on = timezone.localdate()
    site.guarantee_end = add_months(site.received_on, int(_p("guarantee.months", site.entity_id)))


def guard_close(site: Site, actor, data) -> None:
    """RG10 final acceptance after the guarantee period; releases the retention to the contractor."""
    on = dt.date.fromisoformat(data["on"]) if data.get("on") else timezone.localdate()
    require(site.guarantee_end is not None and on >= site.guarantee_end, "RG10",
            _("The guarantee period is not over."))
    require(not site.statements.exclude(status="invoiced").exists(), "RG10",
            _("Every progress statement must be invoiced."))
    retained = site.statements.aggregate(s=Sum("retention"))["s"] or ZERO
    if retained:
        bill(entity_id=site.entity_id, customer=site.client, actor=actor, origin=f"{M}.site:{site.pk}",
             lines=[{"label": _("Release of retention — %(s)s") % {"s": site.code}, "quantity": 1,
                     "unit_price": retained, "tax_rate": site.tax_rate}])


# ── Progress statements ──────────────────────────────────────────────────────────────────────

def _previous(st: ProgressStatement) -> Decimal:
    last = ProgressStatement.objects.filter(site_id=st.site_id, period_end__lt=st.period_end).exclude(
        pk=st.pk).order_by("-period_end").first()
    return last.cumulative if last else ZERO


def _previous_quantity(st: ProgressStatement, item_id: int) -> Decimal:
    line = StatementLine.objects.filter(statement__site_id=st.site_id, statement__period_end__lt=st.period_end,
                                        item_id=item_id).order_by("-statement__period_end").first()
    return line.cumulative_quantity if line else ZERO


def validate_statement(st: ProgressStatement) -> None:
    require(st.site.status == "in_progress", "RG04", _("Statements are made for a site in progress."), "site")
    require(not ProgressStatement.objects.filter(site_id=st.site_id, status="draft").exclude(pk=st.pk).exists(),
            "RG04", _("Another statement of this site is still a draft."))


@transaction.atomic
def set_progress(st: ProgressStatement, actor, data: dict) -> ProgressStatement:
    """RG05 cumulative quantities: never below the previous statement, ≤ estimate × (1 + P02 %)."""
    ensure_perm(actor, f"{M}.change_progressstatement", entity_id=st.entity_id)
    require(st.status == "draft", "RG05", _("Only a draft statement can be changed."))
    overrun = 1 + Decimal(str(_p("progress.max_overrun", st.entity_id))) / 100
    items = {str(k): Decimal(str(v)) for k, v in (data.get("progress") or {}).items()}
    errors = {}
    for item_id, qty in items.items():
        item = EstimateLine.objects.filter(pk=item_id, estimate__site_id=st.site_id,
                                           estimate__status="accepted").first()
        if item is None:
            errors[item_id] = [_("Unknown item of an accepted estimate.")]
            continue
        if qty < _previous_quantity(st, item.pk):
            errors[item_id] = [_("[RG05] Below the quantity of the previous statement.")]
        elif qty > item.quantity * overrun:
            errors[item_id] = [_("[RG05] Above the estimated quantity.")]
        else:
            StatementLine.objects.update_or_create(statement=st, item=item, defaults={
                "entity_id": st.entity_id, "cumulative_quantity": qty,
                "cumulative_amount": line_amount(qty, item.unit_price)})
    if errors:
        raise BusinessRuleError("RG05", str(errors), "progress")
    compute_statement(st)
    return st


def compute_statement(st: ProgressStatement) -> None:
    """RG06 period = cumulative − previous; RG07 retention = period × rate;
    RG08 advance recovery = period × advance / contract, never beyond the remaining advance."""
    site = Site.objects.get(pk=st.site_id)
    # items not restated keep their previous cumulative
    cumulative = ZERO
    for item in EstimateLine.objects.filter(estimate__site=site, estimate__status="accepted"):
        line = st.lines.filter(item=item).first()
        qty = line.cumulative_quantity if line else _previous_quantity(st, item.pk)
        cumulative += line_amount(qty, item.unit_price)
    st.cumulative, st.previous = cumulative, _previous(st)
    st.period_amount = st.cumulative - st.previous
    st.retention = q(st.period_amount * site.retention_rate / 100)
    recovered = (site.statements.exclude(pk=st.pk).aggregate(s=Sum("advance_recovery"))["s"] or ZERO)
    share = q(st.period_amount * site.advance_amount / site.contract_amount) if site.contract_amount else ZERO
    st.advance_recovery = min(share, site.advance_amount - recovered)
    st.net_untaxed = st.period_amount - st.retention - st.advance_recovery
    st.save(update_fields=["cumulative", "previous", "period_amount", "retention", "advance_recovery",
                           "net_untaxed"])


def guard_validate_statement(st: ProgressStatement, actor, data) -> None:
    require(st.lines.exists() and st.period_amount >= 0, "RG06", _("The statement has no progress."))
    if not st.number:
        assign_number(st, module=M, setting="numbering.statement_pattern", name="statement", on=st.period_end)


def effect_invoice_statement(st: ProgressStatement, actor, data) -> None:
    site = st.site
    lines = [{"label": _("Works of the period — %(n)s") % {"n": st.number}, "quantity": 1,
              "unit_price": st.period_amount, "tax_rate": site.tax_rate}]
    if st.retention:
        lines.append({"label": _("Retention %(r)s %%") % {"r": site.retention_rate}, "quantity": 1,
                      "unit_price": -st.retention, "tax_rate": site.tax_rate})
    if st.advance_recovery:
        lines.append({"label": _("Advance recovery"), "quantity": 1, "unit_price": -st.advance_recovery,
                      "tax_rate": site.tax_rate})
    st.invoice = bill(entity_id=st.entity_id, customer=site.client, lines=lines, actor=actor,
                      origin=f"{M}.statement:{st.pk}")


# ── Subcontracts, materials ──────────────────────────────────────────────────────────────────

def guard_subcontract(sc: Subcontract, actor, data) -> None:
    if _p("subcontract.client_approval", sc.entity_id):
        require(sc.approved_by_client, "RG11", _("The client must approve the subcontractor."))


@transaction.atomic
def pay_subcontractor(sc: Subcontract, actor, data) -> Subcontract:
    """RG12 payments ≤ amount × (1 − retention) until completion."""
    ensure_perm(actor, f"{M}.pay_subcontract", entity_id=sc.entity_id)
    sc = Subcontract.objects.select_for_update().get(pk=sc.pk)
    amount = Decimal(str(data.get("amount", "0")))
    ceiling = sc.amount if sc.status == "completed" else q(sc.amount * (1 - sc.retention_rate / 100))
    require(sc.status in ("active", "completed") and ZERO < amount <= ceiling - sc.paid, "RG12",
            _("The payment exceeds what is due to the subcontractor."), "amount")
    sc.paid += amount
    sc.save(update_fields=["paid"])
    audit.log(actor=actor, action="pay", obj=sc, data={"amount": str(amount)})
    return sc


def issue_material(site: Site, actor, data) -> dict:
    """F08 material taken from stock for the site (stock consumption, module 19)."""
    ensure_perm(actor, f"{M}.issue_material", entity_id=site.entity_id)
    require(site.status == "in_progress", "RG04", _("The site is not in progress."))
    from modules.products.models import Product
    product = Product.objects.get(pk=data["product_id"], entity_id=site.entity_id)
    qty = Decimal(str(data["quantity"]))
    move = stock_move(entity_id=site.entity_id, product=product, quantity=qty, kind="consumption",
                      reference=f"{M}.site:{site.code}", actor=actor)
    mi = MaterialIssue.objects.create(entity_id=site.entity_id, site=site, product=product, quantity=qty,
                                      date=timezone.localdate(), stock_move_id=move.pk, created_by=actor)
    return {"material_issue": mi.pk, "stock_move": move.pk}


def order_materials(site: Site, actor, data) -> dict:
    """F09 purchase order for the site (module 18)."""
    ensure_perm(actor, f"{M}.issue_material", entity_id=site.entity_id)
    from modules.contacts.models import Contact
    from modules.products.models import Product
    supplier = Contact.objects.get(pk=data["supplier_id"], entity_id=site.entity_id)
    lines = [{"product": Product.objects.get(pk=x["product_id"], entity_id=site.entity_id),
              "quantity": x["quantity"], **({"unit_price": x["unit_price"]} if "unit_price" in x else {})}
             for x in data.get("lines", [])]
    po = purchase(entity_id=site.entity_id, supplier=supplier, lines=lines, origin=f"{M}.site:{site.code}",
                  actor=actor)
    return {"purchase_order": po.pk}


def site_margin(site: Site, actor=None, data=None) -> dict:
    """R01 contract, invoiced, subcontracts, materials (purchase price) and gross margin."""
    invoiced = site.statements.filter(status="invoiced").aggregate(s=Sum("period_amount"))["s"] or ZERO
    sub = site.subcontracts.exclude(status="terminated").aggregate(s=Sum("amount"))["s"] or ZERO
    materials = sum((mi.quantity * (mi.product.purchase_price or ZERO) for mi in
                     site.material_issues.select_related("product")), ZERO)
    progress = (invoiced / site.contract_amount * 100) if site.contract_amount else ZERO
    return {"contract": str(site.contract_amount), "invoiced": str(invoiced), "subcontracts": str(sub),
            "materials": str(q(materials)), "margin": str(q(invoiced - sub - materials)),
            "progress_percent": str(q(progress))}
