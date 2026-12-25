"""REST API of module 26 (mounted under /api/v1/tax/). Thin views: parse, call a service, serialize."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.currencies import parse_amount, valid_code
from omni.core.permissions import ensure_perm, permissions_in

from . import permissions as P
from . import services as svc
from .models import Tax, TaxGroup, TaxMapping, TaxRegime


def entity_of(request) -> int:
    try:
        return int(request.query_params.get("entity") or request.data.get("entity_id") or 0)
    except (TypeError, ValueError, AttributeError):
        return 0


def parse_date(value, field: str, default: dt.date | None = None) -> dt.date | None:
    if not value:
        return default
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as e:
        raise ValidationError({field: [_("Invalid date.")]}) from e


def _tax(t: Tax) -> dict:
    today = timezone.localdate()
    current = svc.rate_at(t, today)
    return {"id": str(t.pk), "code": t.code, "name": t.name, "kind": t.kind, "scope": t.scope, "cascade": t.cascade,
            "withholding": t.withholding, "account_sale": t.account_sale, "account_purchase": t.account_purchase,
            "report_tag": t.report_tag, "is_active": t.is_active,
            "rate": str(current) if current is not None else None,
            "rates": [{"value": str(r.value), "valid_from": r.valid_from.isoformat(),
                       "valid_until": r.valid_until.isoformat() if r.valid_until else None} for r in t.rates.all()]}


def _group(g: TaxGroup) -> dict:
    return {"id": str(g.pk), "code": g.code, "name": g.name,
            "taxes": [i.tax.code for i in g.items.select_related("tax")]}


@api_view(["GET", "POST"])
def taxes(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        t = svc.create_tax(actor=request.user, entity_id=entity_id, code=str(d.get("code", "")),
                           name=str(d.get("name", "")), value=d.get("value"),
                           valid_from=parse_date(d.get("valid_from"), "valid_from"),
                           **{k: d[k] for k in svc.FIELDS if k in d and k != "name"})
        return Response(_tax(t), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Tax.objects.filter(entity_id=entity_id).prefetch_related("rates")
    if request.query_params.get("state") != "all":
        qs = qs.filter(archived_at__isnull=True)
    return Response({"data": [_tax(t) for t in qs], "can": permissions_in(request.user, entity_id, P.ALL)})


@api_view(["PATCH"])
def tax_detail(request, pk):
    t = get_object_or_404(Tax, pk=pk)
    fields = {k: request.data[k] for k in svc.FIELDS if k in request.data}
    return Response(_tax(svc.update_tax(actor=request.user, tax=t, **fields)))


@api_view(["POST"])
def tax_rates(request, pk):
    t = get_object_or_404(Tax, pk=pk)
    start = parse_date(request.data.get("valid_from"), "valid_from")
    if start is None:
        raise ValidationError({"valid_from": [_("This field is required.")]})
    svc.add_rate(actor=request.user, tax=t, value=request.data.get("value"), valid_from=start,
                 valid_until=parse_date(request.data.get("valid_until"), "valid_until"))
    return Response(_tax(t), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def tax_action(request, pk, action: str):
    t = get_object_or_404(Tax, pk=pk)
    fn = svc.archive_tax if action == "archive" else svc.restore_tax
    return Response(_tax(fn(actor=request.user, tax=t)))


@api_view(["GET", "POST"])
def groups(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        g = svc.save_group(actor=request.user, entity_id=entity_id, code=str(d.get("code", "")),
                           name=str(d.get("name", "")), tax_codes=[str(c) for c in d.get("taxes") or []])
        return Response(_group(g), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    return Response({"data": [_group(g) for g in TaxGroup.objects.filter(entity_id=entity_id,
                                                                          archived_at__isnull=True)]})


@api_view(["PUT"])
def group_detail(request, pk):
    g = get_object_or_404(TaxGroup, pk=pk)
    d = request.data
    g = svc.save_group(actor=request.user, entity_id=g.entity_id, code=g.code, name=str(d.get("name", g.name)),
                       tax_codes=[str(c) for c in d.get("taxes") or []], group=g)
    return Response(_group(g))


@api_view(["GET", "POST"])
def regimes(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        svc.set_mapping(actor=request.user, entity_id=entity_id, regime_code=str(d.get("regime", "")),
                        source_code=str(d.get("source", "")), target_code=str(d.get("target") or ""))
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    maps = TaxMapping.objects.filter(entity_id=entity_id).select_related("regime", "source", "target")
    return Response({"data": [{"code": r.code, "label": r.label(), "mappings": [
        {"source": m.source.code, "target": m.target.code if m.target else ""} for m in maps if m.regime_id == r.pk]}
        for r in TaxRegime.objects.filter(entity_id=entity_id, is_active=True)]})


@api_view(["POST"])
def install(request):
    entity_id = entity_of(request)
    return Response(svc.install_defaults(entity_id=entity_id, actor=request.user))


@api_view(["POST"])
def compute(request):
    """Simulate or compute the taxes of a document: {date, currency, direction, regime, prices_include_tax,
    lines: [{key, amount, quantity, taxes: [codes], group}]}."""
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    d = request.data
    currency = str(d.get("currency") or svc.entity_currency(entity_id)).upper()
    if not valid_code(currency):
        raise ValidationError({"currency": [_("Enter a 3-letter ISO 4217 currency code.")]})
    raw = d.get("lines") or []
    if not isinstance(raw, list) or not raw:
        raise ValidationError({"lines": [_("Add at least one line.")]})
    lines = [svc.Line(key=str(x.get("key", i)), amount=parse_amount(x.get("amount"), f"lines.{i}.amount"),
                      quantity=parse_amount(x.get("quantity", 1), f"lines.{i}.quantity"),
                      taxes=[str(c) for c in x.get("taxes") or []], group=str(x.get("group") or ""))
             for i, x in enumerate(raw)]
    include = d.get("prices_include_tax")
    return Response(svc.compute(entity_id=entity_id, on=parse_date(d.get("date"), "date", timezone.localdate()),
                                lines=lines, currency=currency, direction=str(d.get("direction") or "sale"),
                                regime=str(d.get("regime") or ""),
                                prices_include=None if include is None else bool(include)))



