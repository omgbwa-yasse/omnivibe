"""REST API of module 30 (mounted under /api/v1/fixed-assets/). Thin views: services do the work."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import ensure_perm

from . import permissions as P
from . import services as svc
from .defaults import install
from .models import Asset, Category, Count, Inventory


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


def _category(c: Category) -> dict:
    return {"id": c.pk, "code": c.code, "label": c.label(), "asset_account": c.asset_account,
            "depreciation_account": c.depreciation_account, "expense_account": c.expense_account,
            "disposal_expense_account": c.disposal_expense_account,
            "disposal_income_account": c.disposal_income_account, "method": c.method, "years": c.years,
            "is_active": c.is_active}


def _asset(a: Asset, *, full: bool = False) -> dict:
    acc_dep = svc.accumulated(a)
    out = {"id": str(a.pk), "number": a.number, "name": a.name, "category_id": a.category_id,
           "category": a.category.label(), "state": a.state, "acquisition_date": a.acquisition_date.isoformat(),
           "in_service_date": a.in_service_date.isoformat() if a.in_service_date else None, "cost": str(a.cost),
           "gross": str(a.gross), "accumulated": str(acc_dep), "book_value": str(a.gross - acc_dep),
           "method": a.method, "years": a.years, "location": a.location, "holder": a.holder,
           "parent_id": str(a.parent_id or "")}
    if full:
        out.update({
            "salvage_value": str(a.salvage_value), "revaluation": str(a.revaluation), "supplier": a.supplier,
            "invoice_reference": a.invoice_reference, "serial_number": a.serial_number, "unit_id": a.unit_id,
            "section_code": a.section_code, "note": a.note,
            "parent": str(a.parent) if a.parent_id else "",
            "disposal_date": a.disposal_date.isoformat() if a.disposal_date else None,
            "disposal_price": str(a.disposal_price) if a.disposal_price is not None else None,
            "disposal_result": str(a.disposal_result) if a.disposal_result is not None else None,
            "disposal_reason": a.disposal_reason, "disposal_entry": a.disposal_entry,
            "plan": [{"id": str(x.pk), "year": x.year, "date": x.date.isoformat(), "amount": str(x.amount),
                      "cumulative": str(x.cumulative), "book_value": str(x.book_value), "state": x.state,
                      "entry_number": x.entry_number} for x in a.plan.all()],
            "components": [_asset(c) for c in a.components.select_related("category")],
            "revaluations": [{"date": r.date.isoformat(), "previous_value": str(r.previous_value),
                              "new_value": str(r.new_value), "reason": r.reason, "entry_number": r.entry_number}
                             for r in a.revaluations.all()],
        })
    return out


def _asset_data(d) -> dict:
    keys = ("name", "location", "holder", "section_code", "serial_number", "note", "supplier", "invoice_reference",
            "cost", "salvage_value", "method", "years", "category", "parent")
    out = {k: d.get(k) for k in keys if k in d}
    if "category_id" in d:
        out["category"] = d.get("category_id")
    if "parent_id" in d:
        out["parent"] = d.get("parent_id") or None
    if "acquisition_date" in d:
        out["acquisition_date"] = parse_date(d.get("acquisition_date"), "acquisition_date")
    if d.get("unit_id") not in (None, ""):
        out["unit_id"] = int(d.get("unit_id"))
    return out


@api_view(["GET", "POST"])
def categories(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        c = svc.save_category(actor=request.user, entity_id=entity_id, code=str(d.get("code", "")),
                              label=str(d.get("label", "")), asset_account=str(d.get("asset_account", "")),
                              depreciation_account=str(d.get("depreciation_account", "")),
                              expense_account=str(d.get("expense_account", "")),
                              disposal_expense_account=str(d.get("disposal_expense_account") or "81"),
                              disposal_income_account=str(d.get("disposal_income_account") or "82"),
                              method=str(d.get("method") or "linear"), years=int(d.get("years") or 5))
        return Response(_category(c), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Category.objects.filter(entity_id=entity_id)
    if not qs.exists():
        install(entity_id)                                   # T11 — delivered once the chart exists
    if request.query_params.get("state") != "all":
        qs = qs.filter(is_active=True)
    return Response({"data": [_category(c) for c in qs], "can": svc.can(request.user, entity_id)})


@api_view(["PATCH"])
def category_detail(request, pk):
    c = get_object_or_404(Category, pk=pk)
    d = request.data
    if set(d.keys()) <= {"is_active", "entity_id"}:
        c = svc.set_category_active(actor=request.user, category=c, active=bool(d.get("is_active")))
    else:
        c = svc.save_category(actor=request.user, entity_id=c.entity_id, code=str(d.get("code") or c.code),
                              label=str(d.get("label") or c.label()),
                              asset_account=str(d.get("asset_account") or c.asset_account),
                              depreciation_account=str(d.get("depreciation_account") or c.depreciation_account),
                              expense_account=str(d.get("expense_account") or c.expense_account),
                              disposal_expense_account=str(d.get("disposal_expense_account")
                                                           or c.disposal_expense_account),
                              disposal_income_account=str(d.get("disposal_income_account")
                                                          or c.disposal_income_account),
                              method=str(d.get("method") or c.method), years=int(d.get("years") or c.years),
                              category=c)
    return Response(_category(c))


@api_view(["GET", "POST"])
def assets(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        a = svc.save_asset(actor=request.user, entity_id=entity_id, **_asset_data(request.data))
        return Response(_asset(a, full=True), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    p = request.query_params
    qs = Asset.objects.filter(entity_id=entity_id).select_related("category")
    st = p.get("state") or "active"
    if st == "active":
        qs = qs.filter(state__in=[Asset.State.DRAFT, Asset.State.IN_SERVICE])
    elif st != "all":
        qs = qs.filter(state=st)
    if c := p.get("category"):
        qs = qs.filter(category__code=c)
    if q := (p.get("q") or "").strip():
        qs = qs.filter(Q(name__icontains=q) | Q(number__icontains=q) | Q(location__icontains=q)
                       | Q(holder__icontains=q) | Q(serial_number__icontains=q))
    return Response({"data": [_asset(a) for a in qs[:500]], "total": qs.count(),
                     "can": svc.can(request.user, entity_id)})


@api_view(["GET", "PATCH", "DELETE"])
def asset_detail(request, pk):
    a = get_object_or_404(Asset.objects.select_related("category", "parent"), pk=pk)
    if request.method == "DELETE":
        svc.delete_asset(actor=request.user, asset=a)
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        a = svc.save_asset(actor=request.user, entity_id=a.entity_id, asset=a, **_asset_data(request.data))
    ensure_perm(request.user, P.VIEW, entity_id=a.entity_id)
    return Response({**_asset(a, full=True), "can": svc.can(request.user, a.entity_id)})


@api_view(["POST"])
def asset_action(request, pk, action: str):
    a = get_object_or_404(Asset, pk=pk)
    d, u = request.data, request.user
    today = timezone.localdate()
    if action == "in-service":
        a = svc.put_in_service(actor=u, asset=a, date=parse_date(d.get("date"), "date"))
    elif action in ("dispose", "scrap"):
        a = svc.dispose(actor=u, asset=a, date=parse_date(d.get("date"), "date", today), price=d.get("price") or 0,
                        counterpart_account=str(d.get("counterpart_account") or ""), reason=str(d.get("reason", "")),
                        scrap=action == "scrap")
    else:
        svc.revalue(actor=u, asset=a, date=parse_date(d.get("date"), "date", today), new_value=d.get("new_value"),
                    reason=str(d.get("reason", "")))
        a.refresh_from_db()
    return Response(_asset(a, full=True))


@api_view(["POST"])
def depreciation(request):
    entity_id = entity_of(request)
    until = parse_date(request.data.get("until"), "until", timezone.localdate())
    r = svc.post_depreciation(actor=request.user, entity_id=entity_id, until=until)
    return Response({"lines": r["lines"], "total": str(r["total"])})


@api_view(["GET"])
def register(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    try:
        year = int(request.query_params.get("year") or timezone.localdate().year)
    except ValueError:
        raise ValidationError({"year": [_("Enter the year.")]}) from None
    r = svc.register(entity_id, year)
    rows = [{k: (str(v) if not isinstance(v, (int, str)) else v) for k, v in row.items()} for row in r["rows"]]
    return Response({"year": year, "rows": rows, "can": svc.can(request.user, entity_id)})


def _inventory(i: Inventory, *, full: bool = False) -> dict:
    counts = list(i.counts.select_related("asset")) if full else None
    tally = {s: 0 for s in Count.Status.values}
    for s in i.counts.values_list("status", flat=True):
        tally[s] += 1
    out = {"id": str(i.pk), "name": i.name, "date": i.date.isoformat(), "location": i.location, "state": i.state,
           "tally": tally}
    if full:
        out["counts"] = [{"id": str(c.pk), "asset_id": str(c.asset_id), "number": c.asset.number,
                          "name": c.asset.name, "location": c.asset.location, "status": c.status,
                          "location_seen": c.location_seen, "note": c.note} for c in counts]
    return out


@api_view(["GET", "POST"])
def inventories(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        i = svc.open_inventory(actor=request.user, entity_id=entity_id, name=str(d.get("name", "")),
                               date=parse_date(d.get("date"), "date", timezone.localdate()),
                               location=str(d.get("location", "")))
        return Response(_inventory(i), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    return Response({"data": [_inventory(i) for i in Inventory.objects.filter(entity_id=entity_id)[:100]],
                     "can": svc.can(request.user, entity_id)})


@api_view(["GET"])
def inventory_detail(request, pk):
    i = get_object_or_404(Inventory, pk=pk)
    ensure_perm(request.user, P.VIEW, entity_id=i.entity_id)
    return Response({**_inventory(i, full=True), "can": svc.can(request.user, i.entity_id)})


@api_view(["POST"])
def inventory_close(request, pk):
    i = svc.close_inventory(actor=request.user, inventory=get_object_or_404(Inventory, pk=pk))
    return Response(_inventory(i))


@api_view(["PATCH"])
def count_detail(request, pk):
    c = get_object_or_404(Count.objects.select_related("inventory"), pk=pk)
    d = request.data
    c = svc.record_count(actor=request.user, count=c, status=str(d.get("status", "")),
                         location_seen=str(d.get("location_seen", "")), note=str(d.get("note", "")))
    return Response({"id": str(c.pk), "status": c.status})
