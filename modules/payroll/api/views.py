"""REST API of module 32 (thin views: rights and rules live in the services)."""
from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit, sequences
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, accessible_entities

from .. import defaults
from .. import models as m
from .. import permissions as perms
from ..pdf import payslip_pdf
from ..services import period as svc
from ..services import recall as recall_svc
from ..services import references as refs
from ..services import reports
from ..services import variables as var_svc
from ..services.common import can, can_see, require
from ..settings import setting
from . import serializers as s


def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data.get("entity_id") if request.method != "GET" else None)
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise NotFound("entity")
    return int(raw)


def _owned(model, request, pk, field="entity_id", **kw):
    ids = list(accessible_entities(request.user).values_list("pk", flat=True))
    return get_object_or_404(model, pk=pk, **{f"{field}__in": ids}, **kw)


def _period(request, pk) -> m.PayPeriod:
    return _owned(m.PayPeriod, request, pk)


def _csv(rows: list[dict], columns: list[str], name: str, headers: list[str] | None = None) -> HttpResponse:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(headers or columns)
    for r in rows:
        w.writerow([r.get(c, "") for c in columns])
    resp = HttpResponse("\ufeff" + buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{name}"'
    return resp


def _pdf(slip: m.Payslip, request) -> HttpResponse:
    audit.log(actor=request.user, action="payroll.payslip_viewed", obj=slip)                # S29
    resp = HttpResponse(payslip_pdf(slip), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="bulletin-{slip.number or slip.period}.pdf"'
    return resp


# ── F21: my payslips ────────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def me(request):
    entity_id = _entity(request)
    e = hr.employee_for_user(request.user.pk, entity_id)
    if e is None:
        return Response({"employee": None, "payslips": []})
    slips = m.Payslip.objects.filter(employee=e, period__status=m.PayPeriod.Status.CLOSED).select_related("period")
    return Response({"employee": {"id": str(e.pk), "name": e.full_name, "number": e.number},
                     "payslips": s.PayslipSerializer(slips.order_by("-period__starts_on")[:36], many=True).data})


# ── Periods ─────────────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def periods(request):
    entity_id = _entity(request)
    if request.method == "POST":
        try:
            year, month = int(request.data.get("year")), int(request.data.get("month"))
        except (TypeError, ValueError):
            raise ValidationError({"month": [_("Choose the year and the month.")]}) from None
        p = svc.open_period(actor=request.user, entity_id=entity_id, year=year, month=month)
        return Response(s.PeriodSerializer(p).data, status=status.HTTP_201_CREATED)
    if not can(request.user, perms.VIEW, entity_id, None) and not can(request.user, perms.PREPARE, entity_id):
        raise PermissionDenied(perms.VIEW)
    return Response(s.PeriodSerializer(m.PayPeriod.objects.filter(entity_id=entity_id)[:36], many=True).data)


@api_view(["GET"])
def period_detail(request, pk):
    """Period, its visible payslips, anomalies, variables and the actions allowed to the reader."""
    p = _period(request, pk)
    slips = [x for x in p.payslips.select_related("employee") if can_see(request.user, x.employee)]
    if not slips and not can(request.user, perms.PREPARE, p.entity_id) and \
            not can(request.user, perms.VIEW, p.entity_id, None):
        raise PermissionDenied(perms.VIEW)
    variables = m.VariableElement.objects.filter(period=p).select_related("employee", "item", "recall__origin")
    variables = [v for v in variables if can_see(request.user, v.employee)]
    u = request.user
    allowed = []
    if p.status in ("open", "calculated") and can(u, perms.PREPARE, p.entity_id):
        allowed += ["calculate", "variables"]
    if p.status == "calculated" and can(u, perms.VALIDATE, p.entity_id) and p.calculated_by_id != u.pk:
        allowed.append("validate")
    if p.status == "validated" and can(u, perms.VALIDATE, p.entity_id):
        allowed.append("unvalidate")
    if p.status == "validated" and can(u, perms.CLOSE, p.entity_id):
        allowed.append("close")
    if p.status == "closed" and can(u, perms.CLOSE, p.entity_id):
        allowed.append("distribute")
    return Response({**s.PeriodSerializer(p).data, "allowed_actions": allowed,
                     "payslips": s.PayslipSerializer(slips, many=True).data,
                     "anomalies": reports.anomalies(p),
                     "variables": s.VariableSerializer(variables, many=True).data,
                     "declarations": s.DeclarationSerializer(p.declarations.select_related("declaration_type"),
                                                             many=True).data})


@api_view(["POST"])
def period_action(request, pk, action: str):
    p = _period(request, pk)
    u = request.user
    if action == "calculate":
        return Response(svc.calculate(actor=u, period=p, employee_ids=request.data.get("employee_ids") or None))
    handlers = {"validate": svc.validate, "unvalidate": svc.unvalidate, "close": svc.close}
    if action in handlers:
        return Response(s.PeriodSerializer(handlers[action](actor=u, period=p)).data)
    if action == "distribute":
        return Response({"distributed": svc.distribute(actor=u, period=p)})
    raise NotFound(action)


@api_view(["POST"])
def simulate(request, pk):
    """F10 — simulation for one employee, with optional inputs {item_code: {quantity, rate, amount}}."""
    p = _period(request, pk)
    e = get_object_or_404(Employee, pk=request.data.get("employee_id"), entity_id=p.entity_id)
    items = {i.code: i.pk for i in m.PayItem.objects.filter(entity_id=p.entity_id)}
    overrides = {}
    for code, given in (request.data.get("inputs") or {}).items():
        if code in items:
            overrides[items[code]] = {k: Decimal(str(given[k])) if given.get(k) not in (None, "") else None
                                      for k in ("quantity", "rate", "amount")}
    res = svc.simulate(actor=request.user, employee=e, period=p, overrides=overrides)
    if res is None:
        raise ValidationError({"__all__": ["No contract in force in this period."]})
    return Response({"employee": e.full_name, "paid_days": str(res.paid_days), "gross": str(res.gross),
                     "deductions": str(res.deductions), "net": str(res.net),
                     "employer_charges": str(res.employer_charges),
                     "bases": {k: str(v) for k, v in res.bases.items()},
                     "lines": [{"code": ln.item.code, "label": ln.label, "kind": ln.item.kind,
                                "base": str(ln.base) if ln.base is not None else "",
                                "rate": str(ln.rate) if ln.rate is not None else "", "amount": str(ln.amount),
                                "employer_amount": str(ln.employer_amount), "trace": ln.trace} for ln in res.lines],
                     "anomalies": [{"code": c, "blocking": b, "message": msg} for c, b, msg in res.anomalies],
                     "unverified": sorted(res.unverified)})


@api_view(["GET", "POST"])
def variables(request, pk):
    p = _period(request, pk)
    if request.method == "POST":
        e = get_object_or_404(Employee, pk=request.data.get("employee_id"), entity_id=p.entity_id)
        item = get_object_or_404(m.PayItem, pk=request.data.get("item_id"), entity_id=p.entity_id)
        v = var_svc.add_variable(actor=request.user, period=p, employee=e, item=item,
                                 quantity=request.data.get("quantity"), rate=request.data.get("rate"),
                                 amount=request.data.get("amount"), note=str(request.data.get("note", "")))
        return Response(s.VariableSerializer(v).data, status=status.HTTP_201_CREATED)
    require(request.user, perms.PREPARE, p.entity_id)
    return Response(s.VariableSerializer(p.variables.select_related("employee", "item"), many=True).data)


@api_view(["DELETE"])
def variable_delete(request, pk):
    var_svc.delete_variable(actor=request.user, variable=_owned(m.VariableElement, request, pk))
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def import_variables(request, pk):
    p = _period(request, pk)
    f = request.FILES.get("file")
    if f is None:
        raise ValidationError({"file": ["A file is required."]})
    if f.size > 5 * 1024 * 1024:
        raise ValidationError({"file": ["File too large (5 MB max)."]})
    try:
        content = f.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValidationError({"file": ["The file must be UTF-8 text (CSV)."]}) from None
    dry_run = str(request.data.get("dry_run")).lower() in ("true", "1", "on")
    return Response(var_svc.import_variables(actor=request.user, period=p, content=content, dry_run=dry_run))


@api_view(["POST"])
def acknowledge(request, pk):
    a = svc.acknowledge(actor=request.user, anomaly=_owned(m.PayAnomaly, request, pk),
                        note=str(request.data.get("note", "")))
    return Response({"id": str(a.pk), "acknowledged": True})


# ── Payslips ────────────────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def payslip(request, pk):
    slip = _owned(m.Payslip, request, pk)
    if not can_see(request.user, slip.employee):
        raise NotFound("payslip")
    is_own = slip.employee.user_id == request.user.pk
    if is_own and slip.period.status != m.PayPeriod.Status.CLOSED and \
            not can(request.user, perms.VIEW, slip.entity_id, slip.employee.unit_id):
        raise NotFound("payslip")
    if request.query_params.get("as") == "pdf":
        return _pdf(slip, request)
    audit.log(actor=request.user, action="payroll.payslip_viewed", obj=slip)
    return Response({**s.PayslipSerializer(slip).data,
                     "lines": s.LineSerializer(slip.lines.all(), many=True).data,
                     "anomalies": [{"code": a.code, "blocking": a.blocking, "message": a.message}
                                   for a in slip.anomalies.all()]})


# ── Recalls (F14) ───────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def recalls(request):
    entity_id = _entity(request)
    if request.method == "POST":
        e = get_object_or_404(Employee, pk=request.data.get("employee_id"), entity_id=entity_id)
        origin = get_object_or_404(m.PayPeriod, pk=request.data.get("origin_id"), entity_id=entity_id)
        r = recall_svc.create_recall(actor=request.user, employee=e, origin=origin,
                                     changes=request.data.get("changes") or [],
                                     reason=str(request.data.get("reason", "")))
        return Response(s.RecallSerializer(r).data, status=status.HTTP_201_CREATED)
    require(request.user, perms.RECALL, entity_id)
    return Response(s.RecallSerializer(m.Recall.objects.filter(entity_id=entity_id)
                                       .select_related("employee", "origin", "target")[:100], many=True).data)


# ── Reports and declarations (F17–F19) ──────────────────────────────────────────────────────
@api_view(["GET"])
def report(request, pk, name: str):
    p = _period(request, pk)
    require(request.user, perms.REPORT, p.entity_id)
    unit = int(request.query_params["unit"]) if request.query_params.get("unit") else None
    if name == "ledger":
        data = reports.ledger(p, unit)
        if request.query_params.get("as") == "csv":
            cols = ["number", "employee", "payslip", *data["columns"], "gross", "deductions", "net",
                    "employer_charges"]
            return _csv(data["rows"], cols, f"livre-de-paie-{p}.csv",
                        ["Matricule", "Salarié", "Bulletin", *[data["labels"][c] for c in data["columns"]],
                         "Brut", "Retenues", "Net", "Charges patronales"])
        return Response(data)
    builders = {"journal": reports.journal, "cost": reports.cost, "contributions": reports.contributions,
                "gaps": reports.gaps, "anomalies": reports.anomalies}
    if name == "ytd":
        return Response(reports.year_to_date(p.entity_id, p.starts_on.year))
    if name not in builders:
        raise NotFound(name)
    data = builders[name](p)
    if request.query_params.get("as") == "csv" and isinstance(data, list) and data:
        return _csv(data, list(data[0]), f"{name}-{p}.csv")
    return Response(data)


@api_view(["GET", "POST"])
def declaration(request, pk):
    d = _owned(m.Declaration, request, pk)
    require(request.user, perms.REPORT, d.entity_id)
    if request.method == "POST":                                    # mark as filed
        require(request.user, perms.CLOSE, d.entity_id)
        d.filed_at = timezone.now()
        d.save(update_fields=["filed_at", "updated_at"])
        return Response(s.DeclarationSerializer(d).data)
    cols = ["number", "name", "social_number", "payslip", "days", *d.columns]
    return _csv(d.rows, cols, f"{d.declaration_type.code}-{d.period}.csv")


# ── Configuration ───────────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def config(request):
    """References of the entity (no amount of any employee): items with their current version, constants,
    scales, profiles, agencies, declaration types, registration, values to verify, next payslip number."""
    entity_id = _entity(request)
    if not (can(request.user, perms.MANAGE_REFERENCE, entity_id) or can(request.user, perms.PREPARE, entity_id)):
        raise PermissionDenied(perms.MANAGE_REFERENCE)
    on = timezone.localdate()
    items = m.PayItem.objects.filter(entity_id=entity_id).prefetch_related("versions").select_related("agency")
    reg, _c = m.EmployerRegistration.objects.get_or_create(entity_id=entity_id)
    entity = Entity.objects.get(pk=entity_id)
    try:
        preview = sequences.preview(name="payroll.payslip", pattern=str(setting("numbering.payslip_pattern",
                                                                                entity_id)), entity=entity, on=on)
    except (KeyError, ValueError):
        preview = ""
    return Response({
        "items": [{**s.ItemSerializer(i).data, "version": s.VersionSerializer(refs.version_at(i, on)).data
                   if refs.version_at(i, on) else None} for i in items],
        "bases": list(m.Base.objects.filter(entity_id=entity_id).values("id", "code", "name", "ceiling_constant")),
        "constants": [{"id": c.pk, "code": c.code, "name": c.name, "unit": c.unit, "is_system": c.is_system,
                       "value": str(v.value) if (v := refs.constant_at(entity_id, c.code, on)) else None,
                       "valid_from": str(v.valid_from) if v else None, "source": v.source if v else "",
                       "verify": v.verify if v else False}
                      for c in m.Constant.objects.filter(entity_id=entity_id)],
        "scales": [{"id": sc.pk, "code": sc.code, "name": sc.name, "mode": sc.mode,
                    "valid_from": str(v.valid_from) if (v := refs.scale_at(entity_id, sc.code, on)) else None,
                    "verify": v.verify if v else False, "source": v.source if v else "",
                    "brackets": [{"lower": str(b.lower), "upper": str(b.upper) if b.upper is not None else None,
                                  "rate": str(b.rate), "amount": str(b.amount)} for b in v.brackets.all()] if v else []}
                   for sc in m.Scale.objects.filter(entity_id=entity_id)],
        "profiles": [{"id": str(p.pk), "code": p.code, "name": p.name, "is_active": p.is_active,
                      "items": list(p.lines.order_by("item__order").values_list("item__code", flat=True))}
                     for p in m.PayProfile.objects.filter(entity_id=entity_id)],
        "agencies": list(m.Agency.objects.filter(entity_id=entity_id).values("id", "code", "name", "employer_number")),
        "declarations": list(m.DeclarationType.objects.filter(entity_id=entity_id).values(
            "id", "code", "name", "periodicity", "due_day", "columns")),
        "registration": s.RegistrationSerializer(reg).data,
        "to_verify": refs.to_verify(entity_id),
        "next_number": preview,
        "can_manage": can(request.user, perms.MANAGE_REFERENCE, entity_id),
    })


@api_view(["POST"])
def install_defaults(request):
    entity_id = _entity(request)
    require(request.user, perms.MANAGE_REFERENCE, entity_id)
    return Response(defaults.install(entity_id))


@api_view(["PATCH"])
def registration(request):
    entity_id = _entity(request)
    require(request.user, perms.MANAGE_REFERENCE, entity_id)
    reg, _c = m.EmployerRegistration.objects.get_or_create(entity_id=entity_id)
    ser = s.RegistrationSerializer(reg, data=request.data, partial=True)
    ser.is_valid(raise_exception=True)
    ser.save()
    audit.log(actor=request.user, action="payroll.registration", obj=reg, data=ser.validated_data)
    return Response(ser.data)


@api_view(["POST"])
def confirm_value(request):
    entity_id = _entity(request)
    refs.confirm(actor=request.user, entity_id=entity_id, kind=str(request.data.get("kind")),
                 pk=int(request.data.get("id")))
    return Response({"ok": True})


@api_view(["POST"])
def items(request):
    """Client item (not system) with its first version."""
    entity_id = _entity(request)
    require(request.user, perms.MANAGE_REFERENCE, entity_id)
    ser = s.ItemSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    if m.PayItem.objects.filter(entity_id=entity_id, code=ser.validated_data["code"]).exists():
        raise ValidationError({"code": ["This code already exists."]})
    item = m.PayItem.objects.create(entity_id=entity_id, created_by=request.user, **ser.validated_data)
    vdata = {k: request.data.get(k, "") for k in refs.EXPRESSIONS}
    vdata["bases"] = request.data.get("bases") or []
    vdata["valid_from"] = dt.date.fromisoformat(str(request.data.get("valid_from") or timezone.localdate()))
    try:
        refs.add_version(actor=request.user, item=item, data=vdata)
    except ValidationError:
        item.delete()
        raise
    return Response(s.ItemSerializer(item).data, status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
def item_detail(request, pk):
    item = _owned(m.PayItem, request, pk)
    require(request.user, perms.MANAGE_REFERENCE, item.entity_id)
    for field in ("is_active", "printable"):
        if field in request.data:
            setattr(item, field, request.data[field] in (True, "true", "1"))
    if "name" in request.data and not item.is_system:
        item.name = str(request.data["name"])[:150]
    item.save()
    return Response(s.ItemSerializer(item).data)


@api_view(["POST"])
def item_version(request, pk):
    item = _owned(m.PayItem, request, pk)
    data = {k: request.data.get(k, "") for k in refs.EXPRESSIONS}
    data["bases"] = request.data.get("bases") or []
    data["valid_from"] = dt.date.fromisoformat(str(request.data.get("valid_from")))
    data["source"] = str(request.data.get("source", ""))
    v = refs.add_version(actor=request.user, item=item, data=data)
    return Response(s.VersionSerializer(v).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def constant_value(request, pk):
    c = _owned(m.Constant, request, pk)
    v = refs.add_constant_value(actor=request.user, constant=c, value=Decimal(str(request.data.get("value"))),
                                valid_from=dt.date.fromisoformat(str(request.data.get("valid_from"))),
                                source=str(request.data.get("source", "")))
    return Response({"value": str(v.value), "valid_from": str(v.valid_from)}, status=status.HTTP_201_CREATED)


@api_view(["GET", "POST"])
def employee_file(request, pk):
    """F06 — payroll file of an employee: profile, payment method, fixed elements."""
    e = _owned(Employee, request, pk)
    if not can_see(request.user, e) or e.user_id == request.user.pk and not can(request.user, perms.PREPARE,
                                                                                 e.entity_id):
        raise NotFound("employee")
    f, _c = m.PayrollFile.objects.get_or_create(employee=e, defaults={"entity_id": e.entity_id})
    if request.method == "POST":
        require(request.user, perms.PREPARE, e.entity_id)
        if request.data.get("item_id"):
            item = get_object_or_404(m.PayItem, pk=request.data["item_id"], entity_id=e.entity_id)
            var_svc.set_fixed(actor=request.user, employee=e, item=item,
                              valid_from=dt.date.fromisoformat(str(request.data.get("valid_from")
                                                                   or timezone.localdate())),
                              amount=request.data.get("amount"), quantity=request.data.get("quantity"),
                              rate=request.data.get("rate"))
        if "profile_id" in request.data:
            f.profile = get_object_or_404(m.PayProfile, pk=request.data["profile_id"], entity_id=e.entity_id) \
                if request.data["profile_id"] else None
        if request.data.get("payment_method"):
            f.payment_method = str(request.data["payment_method"])[:20]
        f.save()
    fixed = m.FixedElement.objects.filter(employee=e).select_related("item").order_by("-valid_from")
    return Response({"employee": {"id": str(e.pk), "name": e.full_name, "number": e.number},
                     "profile_id": str(f.profile_id) if f.profile_id else None, "payment_method": f.payment_method,
                     "fixed": [{"id": str(x.pk), "item": x.item.code, "label": x.item.name,
                                "amount": str(x.amount) if x.amount is not None else "",
                                "quantity": str(x.quantity) if x.quantity is not None else "",
                                "valid_from": str(x.valid_from), "valid_to": str(x.valid_to or "")} for x in fixed]})
