"""REST API of module 119 (mounted under /api/v1/analytic/). Thin views: services do the work."""
from __future__ import annotations

import datetime as dt
import re

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import ensure_perm

from . import permissions as P
from . import services as svc
from .models import AnalyticLine, Axis, DistributionRule, Section

UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def entity_of(request) -> int:
    try:
        return int(request.query_params.get("entity") or request.data.get("entity_id") or 0)
    except (TypeError, ValueError, AttributeError):
        return 0


def parse_date(value, field: str) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as e:
        raise ValidationError({field: [_("Invalid date.")]}) from e


def _bool(value) -> bool:
    return str(value).lower() in ("1", "true", "on", "yes")


def _axis(a: Axis) -> dict:
    return {"id": a.pk, "code": a.code, "label": a.label(), "mandatory": a.mandatory, "is_active": a.is_active,
            "sections": a.sections.filter(is_active=True).count()}


def _section(s: Section) -> dict:
    return {"id": str(s.pk), "axis_id": s.axis_id, "code": s.code, "name": s.name,
            "parent_id": str(s.parent_id or ""), "unit_id": s.unit_id, "is_active": s.is_active}


def _rule(r: DistributionRule) -> dict:
    return {"id": str(r.pk), "axis_id": r.axis_id, "name": r.name, "account_prefix": r.account_prefix,
            "journal_code": r.journal_code, "priority": r.priority, "is_active": r.is_active,
            "starts_on": r.starts_on.isoformat() if r.starts_on else None,
            "ends_on": r.ends_on.isoformat() if r.ends_on else None,
            "shares": [{"section_id": str(s.section_id), "section": s.section.code, "name": s.section.name,
                        "percent": str(s.percent)} for s in r.shares.select_related("section")]}


def _line(a: AnalyticLine) -> dict:
    return {"id": a.pk, "date": a.date.isoformat(), "axis": a.axis.code, "section": a.section.code,
            "section_name": a.section.name, "amount": str(a.amount), "account": a.account_code,
            "kind": a.account_kind, "label": a.label, "entry_id": str(a.entry_id), "entry_number": a.entry_number,
            "journal_line_id": a.journal_line_id, "percent": str(a.percent), "source": a.source}


def _axis_of(request, entity_id: int, field: str = "axis") -> Axis:
    raw = request.query_params.get(field) or request.data.get(f"{field}_id") or request.data.get(field)
    qs = Axis.objects.filter(entity_id=entity_id)
    axis = qs.filter(code=raw).first() or (qs.filter(pk=raw).first() if str(raw).isdigit() else None)
    if axis is None:
        axis = qs.filter(is_active=True).first() if not raw else None
    if axis is None:
        raise ValidationError({field: [_("Choose an axis.")]})
    return axis


@api_view(["GET", "POST"])
def axes(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        a = svc.save_axis(actor=request.user, entity_id=entity_id, code=str(d.get("code", "")),
                          label=str(d.get("label", "")), mandatory=_bool(d.get("mandatory")))
        return Response(_axis(a), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Axis.objects.filter(entity_id=entity_id)
    if request.query_params.get("state") != "all":
        qs = qs.filter(is_active=True)
    return Response({"data": [_axis(a) for a in qs], "can": svc.can(request.user, entity_id)})


@api_view(["PATCH"])
def axis_detail(request, pk):
    a = get_object_or_404(Axis, pk=pk)
    d = request.data
    if "is_active" in d:
        a = svc.set_axis_active(actor=request.user, axis=a, active=_bool(d["is_active"]))
    if "label" in d or "mandatory" in d:
        a = svc.save_axis(actor=request.user, entity_id=a.entity_id, code=a.code,
                          label=str(d.get("label") or a.label()), mandatory=_bool(d.get("mandatory", a.mandatory)),
                          axis=a)
    return Response(_axis(a))


@api_view(["GET", "POST"])
def sections(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        axis = _axis_of(request, entity_id)
        s = svc.save_section(actor=request.user, axis=axis, code=str(d.get("code", "")), name=str(d.get("name", "")),
                             parent_id=d.get("parent_id") or None, unit_id=d.get("unit_id") or None)
        return Response(_section(s), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Section.objects.filter(entity_id=entity_id).select_related("axis")
    if code := request.query_params.get("axis"):
        qs = qs.filter(axis__code=code)
    if request.query_params.get("state") != "all":
        qs = qs.filter(is_active=True)
    return Response({"data": [_section(s) for s in qs]})


@api_view(["PATCH"])
def section_detail(request, pk):
    s = get_object_or_404(Section, pk=pk)
    d = request.data
    if "is_active" in d:
        s = svc.set_section_active(actor=request.user, section=s, active=_bool(d["is_active"]))
    if "name" in d or "parent_id" in d:
        s = svc.save_section(actor=request.user, axis=s.axis, code=s.code, name=str(d.get("name") or s.name),
                             parent_id=d.get("parent_id", s.parent_id) or None,
                             unit_id=d.get("unit_id", s.unit_id) or None, section=s)
    return Response(_section(s))


def _shares_in(d) -> list[dict]:
    shares = d.get("shares")
    if isinstance(shares, list):
        return shares
    ids, pcts = d.getlist("section_id") if hasattr(d, "getlist") else [], (
        d.getlist("percent") if hasattr(d, "getlist") else [])
    return [{"section_id": i, "percent": p} for i, p in zip(ids, pcts, strict=False) if i and p]


@api_view(["GET", "POST"])
def rules(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        axis = _axis_of(request, entity_id)
        r = svc.save_rule(actor=request.user, axis=axis, name=str(d.get("name", "")),
                          account_prefix=str(d.get("account_prefix", "")), shares=_shares_in(d),
                          journal_code=str(d.get("journal_code") or ""), priority=int(d.get("priority") or 10),
                          starts_on=parse_date(d.get("starts_on"), "starts_on"),
                          ends_on=parse_date(d.get("ends_on"), "ends_on"))
        return Response(_rule(r), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = DistributionRule.objects.filter(entity_id=entity_id).select_related("axis")
    if code := request.query_params.get("axis"):
        qs = qs.filter(axis__code=code)
    return Response({"data": [_rule(r) for r in qs]})


@api_view(["PATCH"])
def rule_detail(request, pk):
    r = get_object_or_404(DistributionRule, pk=pk)
    d = request.data
    if "is_active" in d:
        r = svc.set_rule_active(actor=request.user, rule=r, active=_bool(d["is_active"]))
    if "shares" in d or "account_prefix" in d:
        r = svc.save_rule(actor=request.user, axis=r.axis, name=str(d.get("name") or r.name),
                          account_prefix=str(d.get("account_prefix") or r.account_prefix), shares=_shares_in(d),
                          journal_code=str(d.get("journal_code", r.journal_code) or ""),
                          priority=int(d.get("priority") or r.priority),
                          starts_on=parse_date(d.get("starts_on"), "starts_on") if "starts_on" in d else r.starts_on,
                          ends_on=parse_date(d.get("ends_on"), "ends_on") if "ends_on" in d else r.ends_on, rule=r)
    return Response(_rule(r))


@api_view(["GET"])
def lines(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    p = request.query_params
    qs = AnalyticLine.objects.filter(entity_id=entity_id).select_related("axis", "section")
    if code := p.get("axis"):
        qs = qs.filter(axis__code=code)
    if sid := p.get("section"):
        qs = qs.filter(section_id=sid) if UUID_RE.fullmatch(str(sid)) else qs.filter(section__code=sid)
    if start := parse_date(p.get("start"), "start"):
        qs = qs.filter(date__gte=start)
    if end := parse_date(p.get("end"), "end"):
        qs = qs.filter(date__lte=end)
    if jl := p.get("journal_line"):
        qs = qs.filter(journal_line_id=jl)
    try:
        limit, offset = min(max(int(p.get("limit") or 50), 1), 500), max(int(p.get("offset") or 0), 0)
    except ValueError:
        raise ValidationError({"limit": [_("Enter a whole number.")]}) from None
    return Response({"data": [_line(a) for a in qs[offset:offset + limit]], "total": qs.count(), "limit": limit,
                     "offset": offset})


@api_view(["GET"])
def report(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    axis = _axis_of(request, entity_id)
    start, end = parse_date(request.query_params.get("start"), "start"), parse_date(request.query_params.get("end"),
                                                                                    "end")
    return Response({"axis": _axis(axis), "start": start and start.isoformat(), "end": end and end.isoformat(),
                     "rows": svc.section_totals(entity_id, axis, start, end),
                     "to_allocate": len(svc.unallocated(entity_id, axis, start, end)),
                     "can": svc.can(request.user, entity_id)})


@api_view(["GET"])
def unallocated(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    axis = _axis_of(request, entity_id)
    p = request.query_params
    return Response({"axis": _axis(axis), "data": svc.unallocated(entity_id, axis, parse_date(p.get("start"), "start"),
                                                                  parse_date(p.get("end"), "end"))})


@api_view(["POST"])
def allocate(request, line_id: int):
    entity_id = entity_of(request)
    axis = _axis_of(request, entity_id)
    out = svc.reallocate(actor=request.user, entity_id=entity_id, journal_line_id=line_id, axis=axis,
                         shares=_shares_in(request.data))
    return Response({"data": [_line(a) for a in out]})


@api_view(["POST"])
def rebuild(request):
    entity_id = entity_of(request)
    d = request.data
    start, end = parse_date(d.get("start"), "start"), parse_date(d.get("end"), "end")
    if not start or not end:
        raise ValidationError({"start": [_("Choose the period.")]})
    return Response({"created": svc.rebuild(actor=request.user, entity_id=entity_id, start=start, end=end)})


@api_view(["GET"])
def preview(request):
    """Public interface `distribute`, for the entry form: proposed distribution of an account and an amount."""
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    p = request.query_params
    on = parse_date(p.get("date"), "date") or dt.date.today()
    return Response(svc.distribute(entity_id, str(p.get("account", "")), p.get("amount") or "100", on,
                                   str(p.get("journal", ""))))
