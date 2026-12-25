"""REST API of module 128 (thin views: rights and rules live in the services)."""
from __future__ import annotations

import csv
import datetime as dt
import io

from django.core.exceptions import ValidationError
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import configuration, sequences
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, accessible_entities
from omni.core.settings import resolve, set_setting, specs

from .. import defaults
from .. import models as m
from .. import permissions as perms
from ..pdf import register_pdf
from ..services import actions as act
from ..services import attachments as att
from ..services import incidents as inc
from ..services import inspections as insp
from ..services import permits as pmt
from ..services import ppe as ppe_svc
from ..services import references as refs
from ..services import reports, risks
from ..services.common import can, require
from ..settings import setting


# ── helpers ─────────────────────────────────────────────────────────────────────────────────
def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data.get("entity_id") if request.method != "GET" else None)
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise NotFound("entity")
    return int(raw)


def _owned(model, request, pk, **kw):
    ids = list(accessible_entities(request.user).values_list("pk", flat=True))
    return get_object_or_404(model, pk=pk, entity_id__in=ids, **kw)


def _ref(model, entity_id: int, pk, field: str, required: bool = False):
    if not pk:
        if required:
            raise ValidationError({field: _("This field is required.")})
        return None
    try:
        obj = model.objects.filter(pk=pk, entity_id=entity_id).first()
    except (ValueError, ValidationError):
        obj = None
    if obj is None:
        raise ValidationError({field: _("Unknown value.")})
    return obj


def _date(value, field: str, required: bool = True) -> dt.date | None:
    if not value:
        if required:
            raise ValidationError({field: _("This field is required.")})
        return None
    d = parse_date(str(value)[:10])
    if d is None:
        raise ValidationError({field: _("Invalid date.")})
    return d


def _when(value, field: str) -> dt.datetime:
    v = parse_datetime(str(value or ""))
    if v is None:
        d = parse_date(str(value or ""))
        if d is None:
            raise ValidationError({field: _("Invalid date.")})
        v = dt.datetime.combine(d, dt.time(8, 0))
    return timezone.make_aware(v) if timezone.is_naive(v) else v


def _int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _user(value) -> int | None:
    return _int(value) or None


def _iso(v):
    return v.isoformat() if v else None


def _uid(user) -> str:
    if user is None:
        return ""
    return user.get_full_name() or user.get_username()


def _files(user, qs) -> list[dict]:
    return [{"id": str(x.id), "title": x.title, "size": x.size, "content_type": x.content_type,
             "medical": x.medical, "uploaded_by": _uid(x.uploaded_by), "created_at": _iso(x.created_at)}
            for x in att.visible(user, qs.select_related("uploaded_by", "incident"))]


# ── rows ────────────────────────────────────────────────────────────────────────────────────
def _site(s: m.Site) -> dict:
    return {"id": str(s.id), "code": s.code, "name": s.name, "address": s.address, "is_active": s.is_active,
            "unit_id": s.unit_id, "manager_id": s.manager_id,
            "zones": [{"id": str(z.id), "code": z.code, "name": z.name, "is_active": z.is_active}
                      for z in s.zones.all()]}


def _ref_row(x) -> dict:
    row = {"id": str(x.id), "code": x.code, "name": x.name, "is_active": x.is_active, "is_system": x.is_system}
    for f in ("category", "standard", "sizes", "renewal_months", "items", "qualifications", "checklist",
              "max_hours"):
        if hasattr(x, f):
            row[f] = getattr(x, f)
    return row


def _victim(v: m.Victim, medical: bool) -> dict:
    row = {"id": str(v.id), "name": v.name, "employee_id": str(v.employee_id) if v.employee_id else None}
    if medical:   # sensitive fields (manifest) masked without ohs.view_medical
        row.update({"injury": v.injury, "body_part": v.body_part, "lost_days": v.lost_days,
                    "sick_leave_from": _iso(v.sick_leave_from), "sick_leave_to": _iso(v.sick_leave_to),
                    "medical_note": v.medical_note})
    return row


def _action(a: m.Action) -> dict:
    origin = ("incident", a.incident.number) if a.incident_id else (
        ("inspection", a.inspection.number) if a.inspection_id else ("hazard", a.hazard.activity))
    return {"id": str(a.id), "kind": a.kind, "title": a.title, "status": a.status, "due_on": _iso(a.due_on),
            "done_on": _iso(a.done_on), "owner": _uid(a.owner), "task_id": str(a.task_id) if a.task_id else None,
            "origin": origin[0], "origin_label": origin[1],
            "overdue": a.status == "open" and a.due_on < timezone.localdate()}


def _incident(i: m.Incident) -> dict:
    return {"id": str(i.id), "number": i.number, "kind": i.kind, "status": i.status, "title": i.title,
            "site": i.site.name, "zone": i.zone.name if i.zone_id else "", "occurred_at": _iso(i.occurred_at),
            "declarable": i.declarable, "declaration_due": _iso(i.declaration_due),
            "declared_on": _iso(i.declared_on),
            "declaration_late": bool(i.declarable and not i.declared_on and i.declaration_due
                                     and i.declaration_due < timezone.now())}


def _incident_detail(i: m.Incident, user) -> dict:
    manage = can(user, perms.MANAGE, i.entity_id)
    medical = can(user, perms.VIEW_MEDICAL, i.entity_id)
    row = _incident(i)
    allowed = []
    if i.is_open and (manage or (i.status == "reported" and i.reported_by_id == user.pk)):
        allowed += ["victim", "witness"]
    if manage:
        allowed += {"reported": ["investigate", "dismiss", "action"],
                    "investigating": ["investigation", "action", "close", "dismiss"],
                    "actions": ["investigation", "action", "close"]}.get(i.status, [])
        if i.declarable and i.is_open and not i.declared_on:
            allowed.append("declare")
    row.update({"description": i.description, "immediate_measures": i.immediate_measures,
                "reported_by": _uid(i.reported_by), "reported_at": _iso(i.reported_at),
                "investigator": _uid(i.investigator), "causes": i.causes, "findings": i.findings,
                "declaration_ref": i.declaration_ref, "dismiss_reason": i.dismiss_reason,
                "closed_at": _iso(i.closed_at), "medical": medical,
                "victims": [_victim(v, medical) for v in i.victims.select_related("employee")],
                "witnesses": [{"id": str(w.id), "name": w.name, "contact": w.contact, "statement": w.statement}
                              for w in i.witnesses.all()],
                "actions": [_action(a) for a in i.actions.select_related("owner", "incident")],
                "attachments": _files(user, i.attachments.all()),
                "can_attach": i.is_open and (manage or (i.status == "reported" and i.reported_by_id == user.pk)),
                "allowed_actions": allowed})
    return row


def _ppe(x: m.PpeIssue) -> dict:
    return {"id": str(x.id), "employee": x.employee.full_name, "employee_id": str(x.employee_id),
            "item": x.item.name, "item_id": str(x.item_id), "size": x.size, "quantity": x.quantity,
            "issued_on": _iso(x.issued_on), "renew_on": _iso(x.renew_on), "acknowledged": x.acknowledged,
            "status": x.status, "returned_on": _iso(x.returned_on), "note": x.note,
            "renew_due": bool(x.status == "issued" and x.renew_on and x.renew_on <= timezone.localdate())}


def _inspection(x: m.Inspection) -> dict:
    return {"id": str(x.id), "number": x.number, "site": x.site.name, "zone": x.zone.name if x.zone_id else "",
            "template": x.template.name, "items": x.template.items, "planned_on": _iso(x.planned_on),
            "inspector": _uid(x.inspector), "status": x.status, "done_on": _iso(x.done_on), "answers": x.answers,
            "score": x.score, "notes": x.notes, "failed": insp.failed_points(x) if x.status == "done" else [],
            "late": x.status == "planned" and x.planned_on < timezone.localdate(),
            "actions": [_action(a) for a in x.actions.select_related("owner", "inspection")]}


def _permit(p: m.WorkPermit, user) -> dict:
    approve = can(user, perms.APPROVE_PERMIT, p.entity_id) and p.requested_by_id != user.pk
    mine = p.requested_by_id == user.pk
    allowed = []
    if p.status == "requested":
        allowed += (["approve", "reject"] if approve else []) + (["cancel"] if mine or approve else [])
    if p.status == "approved" and (mine or can(user, perms.APPROVE_PERMIT, p.entity_id)):
        allowed.append("close")
    return {"id": str(p.id), "number": p.number, "type": p.ptype.name, "type_id": str(p.ptype_id),
            "checklist": p.ptype.checklist, "qualifications": p.ptype.qualifications, "site": p.site.name,
            "zone": p.zone.name if p.zone_id else "", "work": p.work, "contractor": p.contractor,
            "workers": [w.full_name for w in p.workers.all()], "valid_from": _iso(p.valid_from),
            "valid_to": _iso(p.valid_to), "status": p.status, "precautions": p.precautions,
            "requested_by": _uid(p.requested_by), "approved_by": _uid(p.approved_by), "note": p.note,
            "missing": pmt.missing_qualifications(p) if p.status == "requested" else [],
            "allowed_actions": allowed}


# ── me, dashboard, references ───────────────────────────────────────────────────────────────
def _rights(user, entity_id: int) -> dict:
    return {k: can(user, p, entity_id) for k, p in (
        ("view", perms.VIEW), ("declare", perms.DECLARE), ("manage", perms.MANAGE),
        ("medical", perms.VIEW_MEDICAL), ("approve", perms.APPROVE_PERMIT), ("report", perms.REPORT),
        ("reference", perms.MANAGE_REFERENCE), ("admin", perms.ADMIN))}


@api_view(["GET"])
def me(request):
    entity_id = _entity(request)
    e = hr.employee_for_user(request.user.pk, entity_id)
    return Response({
        "rights": _rights(request.user, entity_id),
        "employee": {"id": str(e.pk), "name": e.full_name} if e else None,
        "ppe": [_ppe(x) for x in m.PpeIssue.objects.filter(employee=e).select_related("employee", "item")]
        if e else [],
        "incidents": [_incident(i) for i in m.Incident.objects.filter(
            entity_id=entity_id, reported_by=request.user).select_related("site", "zone")[:50]],
        "sites": [_site(s) for s in m.Site.objects.filter(entity_id=entity_id).prefetch_related("zones")],
        "kinds": m.Incident.Kind.values,
    })


@api_view(["GET"])
def dashboard(request):
    entity_id = _entity(request)
    if not (can(request.user, perms.REPORT, entity_id) or can(request.user, perms.MANAGE, entity_id)):
        raise PermissionDenied(perms.REPORT)
    return Response(reports.kpis(entity_id, _int(request.query_params.get("year")) or None))


@api_view(["GET", "POST"])
def references(request):
    entity_id = _entity(request)
    if request.method == "POST":
        d = request.data
        kind = str(d.get("kind", ""))
        extra = {k: d[k] for k in ("address", "unit_id", "manager_id", "category", "standard", "sizes",
                                   "renewal_months", "items", "qualifications", "checklist", "max_hours") if k in d}
        obj = refs.save_reference(actor=request.user, entity_id=entity_id, kind=kind, code=str(d.get("code", "")),
                                  name=str(d.get("name", "")), extra=extra,
                                  is_active=d.get("is_active", True) not in (False, "false", "0"))
        return Response(_ref_row(obj), status=status.HTTP_201_CREATED)
    require(request.user, perms.VIEW, entity_id) if not can(request.user, perms.DECLARE, entity_id) else None
    return Response({
        "sites": [_site(s) for s in m.Site.objects.filter(entity_id=entity_id).prefetch_related("zones")],
        "categories": [_ref_row(x) for x in m.HazardCategory.objects.filter(entity_id=entity_id)],
        "ppe": [_ref_row(x) for x in m.PpeItem.objects.filter(entity_id=entity_id)],
        "templates": [_ref_row(x) for x in m.InspectionTemplate.objects.filter(entity_id=entity_id)],
        "permit_types": [_ref_row(x) for x in m.PermitType.objects.filter(entity_id=entity_id)],
    })


@api_view(["POST"])
def zones(request, pk):
    site = _owned(m.Site, request, pk)
    z = refs.save_zone(actor=request.user, site=site, code=str(request.data.get("code", "")),
                       name=str(request.data.get("name", "")),
                       is_active=request.data.get("is_active", True) not in (False, "false", "0"))
    return Response({"id": str(z.id), "code": z.code, "name": z.name}, status=status.HTTP_201_CREATED)


# ── hazards (document unique) ───────────────────────────────────────────────────────────────
def _hazard_data(d, entity_id: int) -> dict:
    out = {k: d[k] for k in ("activity", "description", "existing_measures", "exposed", "severity", "probability",
                             "residual_severity", "residual_probability") if k in d}
    if d.get("site_id"):
        out["site"] = _ref(m.Site, entity_id, d.get("site_id"), "site_id")
    out["zone"] = _ref(m.Zone, entity_id, d.get("zone_id"), "zone_id")
    if d.get("category_id"):
        out["category"] = _ref(m.HazardCategory, entity_id, d.get("category_id"), "category_id")
    if d.get("assessed_on"):
        out["assessed_on"] = _date(d["assessed_on"], "assessed_on")
    return out


@api_view(["GET", "POST"])
def hazards(request):
    entity_id = _entity(request)
    if request.method == "POST":
        h = risks.save_hazard(actor=request.user, entity_id=entity_id, data=_hazard_data(request.data, entity_id))
        return Response({"id": str(h.id), "score": h.score}, status=status.HTTP_201_CREATED)
    require(request.user, perms.VIEW, entity_id)
    rows = risks.register(entity_id, request.query_params.get("site") or None)
    files: dict[str, list] = {}
    for x in att.visible(request.user, m.Attachment.objects.filter(entity_id=entity_id, hazard__isnull=False)
                         .select_related("uploaded_by")):
        files.setdefault(str(x.hazard_id), []).append(
            {"id": str(x.id), "title": x.title, "size": x.size, "medical": x.medical})
    return Response([{**r, "attachments": files.get(r["id"], [])} for r in rows])


@api_view(["POST"])
def hazard_detail(request, pk, action=""):
    h = _owned(m.Hazard, request, pk)
    if action == "archive":
        risks.archive_hazard(actor=request.user, hazard=h)
    elif action == "action":
        act.add_action(actor=request.user, entity_id=h.entity_id, hazard=h, **_action_args(request.data))
    else:
        risks.save_hazard(actor=request.user, entity_id=h.entity_id, hazard=h,
                          data=_hazard_data(request.data, h.entity_id))
    return Response({"ok": True})


@api_view(["GET"])
def hazards_export(request):
    """R01 — the document unique as CSV (opens in a spreadsheet)."""
    entity_id = _entity(request)
    require(request.user, perms.VIEW, entity_id)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow([_("Site"), _("Zone"), _("Category"), _("Activity"), _("Hazard and risk"), _("Exposed"),
                _("Severity"), _("Probability"), _("Score"), _("Existing measures"), _("Residual score"),
                _("Open actions"), _("Assessed on"), _("Review due")])
    for r in risks.register(entity_id, request.query_params.get("site") or None):
        w.writerow([r["site"], r["zone"], r["category"], r["activity"], r["description"], r["exposed"],
                    r["severity"], r["probability"], r["score"], r["existing_measures"], r["residual_score"] or "",
                    r["open_actions"], r["assessed_on"], r["review_due"]])
    resp = HttpResponse("\ufeff" + buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="document-unique.csv"'
    return resp


# ── incidents ───────────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def incidents(request):
    entity_id = _entity(request)
    if request.method == "POST":
        d = request.data
        i = inc.report_incident(
            actor=request.user, entity_id=entity_id, kind=str(d.get("kind", "")),
            site=_ref(m.Site, entity_id, d.get("site_id"), "site_id", required=True),
            zone=_ref(m.Zone, entity_id, d.get("zone_id"), "zone_id"),
            occurred_at=_when(d.get("occurred_at"), "occurred_at"), title=str(d.get("title", "")),
            description=str(d.get("description", "")), immediate_measures=str(d.get("immediate_measures", "")),
            hazard=_ref(m.Hazard, entity_id, d.get("hazard_id"), "hazard_id"))
        return Response(_incident(i), status=status.HTTP_201_CREATED)
    require(request.user, perms.VIEW, entity_id)
    qs = m.Incident.objects.filter(entity_id=entity_id).select_related("site", "zone")
    p = request.query_params
    if p.get("status") == "open":
        qs = qs.filter(status__in=("reported", "investigating", "actions"))
    elif p.get("status"):
        qs = qs.filter(status=p["status"])
    if p.get("kind"):
        qs = qs.filter(kind=p["kind"])
    if p.get("site"):
        qs = qs.filter(site_id=p["site"])
    return Response([_incident(i) for i in qs[:500]])


@api_view(["GET", "POST"])
def incident_detail(request, pk, action=""):
    i = _owned(m.Incident, request, pk)
    u, d = request.user, request.data
    if request.method == "GET":
        if not inc.can_see(u, i):
            raise PermissionDenied(perms.VIEW)
        return Response(_incident_detail(i, u))
    if action == "victim":
        inc.add_victim(actor=u, incident=i, employee=_ref(Employee, i.entity_id, d.get("employee_id"), "employee_id"),
                       external_name=str(d.get("external_name", "")), injury=str(d.get("injury", "")),
                       body_part=str(d.get("body_part", "")), lost_days=_int(d.get("lost_days")),
                       sick_leave_from=_date(d.get("sick_leave_from"), "sick_leave_from", False),
                       sick_leave_to=_date(d.get("sick_leave_to"), "sick_leave_to", False),
                       medical_note=str(d.get("medical_note", "")))
    elif action == "witness":
        inc.add_witness(actor=u, incident=i, name=str(d.get("name", "")), contact=str(d.get("contact", "")),
                        statement=str(d.get("statement", "")))
    elif action == "investigate":
        inc.start_investigation(actor=u, incident=i, investigator_id=_user(d.get("investigator_id")))
    elif action == "investigation":
        inc.save_investigation(actor=u, incident=i, causes=d.get("causes"),
                               findings=d.get("findings") if "findings" in d else None)
    elif action == "declare":
        inc.declare(actor=u, incident=i, declared_on=_date(d.get("declared_on"), "declared_on"),
                    reference=str(d.get("reference", "")))
    elif action == "close":
        inc.close_incident(actor=u, incident=i)
    elif action == "dismiss":
        inc.dismiss_incident(actor=u, incident=i, reason=str(d.get("reason", "")))
    elif action == "action":
        act.add_action(actor=u, entity_id=i.entity_id, incident=i, **_action_args(d))
    else:
        raise NotFound(action)
    i.refresh_from_db()
    return Response(_incident_detail(i, u))


@api_view(["POST"])
def victim_detail(request, pk):
    v = _owned(m.Victim, request, pk)
    d = request.data
    inc.update_victim(actor=request.user, victim=v,
                      lost_days=_int(d["lost_days"]) if d.get("lost_days") not in (None, "") else None,
                      sick_leave_to=_date(d.get("sick_leave_to"), "sick_leave_to", False),
                      injury=d.get("injury"))
    return Response({"ok": True})


def _action_args(d) -> dict:
    """The owner is a user, or an employee with a user account (`owner_employee_id`)."""
    owner = _user(d.get("owner_id"))
    if not owner and d.get("owner_employee_id"):
        e = Employee.objects.filter(pk=d.get("owner_employee_id")).first()
        if e is None or not e.user_id:
            raise ValidationError({"owner_employee_id": _("This employee has no user account.")})
        owner = e.user_id
    return {"title": str(d.get("title", "")), "kind": str(d.get("kind") or "corrective"),
            "owner_id": owner, "due_on": _date(d.get("due_on"), "due_on", False)}


@api_view(["GET"])
def actions(request):
    entity_id = _entity(request)
    require(request.user, perms.VIEW, entity_id)
    qs = m.Action.objects.filter(entity_id=entity_id).select_related("owner", "incident", "hazard", "inspection")
    if request.query_params.get("status"):
        qs = qs.filter(status=request.query_params["status"])
    return Response([_action(a) for a in qs[:500]])


# ── PPE ─────────────────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def ppe(request):
    entity_id = _entity(request)
    if request.method == "POST":
        d = request.data
        x = ppe_svc.issue(actor=request.user,
                          employee=_ref(Employee, entity_id, d.get("employee_id"), "employee_id", required=True),
                          item=_ref(m.PpeItem, entity_id, d.get("item_id"), "item_id", required=True),
                          issued_on=_date(d.get("issued_on"), "issued_on", False), size=str(d.get("size", "")),
                          quantity=_int(d.get("quantity"), 1), note=str(d.get("note", "")))
        return Response(_ppe(x), status=status.HTTP_201_CREATED)
    require(request.user, perms.VIEW, entity_id)
    qs = m.PpeIssue.objects.filter(entity_id=entity_id).select_related("employee", "item")
    p = request.query_params
    if p.get("status"):
        qs = qs.filter(status=p["status"])
    if p.get("employee"):
        qs = qs.filter(employee_id=p["employee"])
    if p.get("due"):
        qs = qs.filter(status="issued", renew_on__lte=timezone.localdate() + dt.timedelta(days=_int(p["due"])))
    return Response([_ppe(x) for x in qs[:1000]])


@api_view(["POST"])
def ppe_action(request, pk, action):
    x = _owned(m.PpeIssue, request, pk)
    if action == "acknowledge":
        ppe_svc.acknowledge(actor=request.user, issue=x)
    elif action in ("return", "lost"):
        ppe_svc.give_back(actor=request.user, issue=x, lost=action == "lost", note=str(request.data.get("note", "")))
    else:
        raise NotFound(action)
    x.refresh_from_db()
    return Response(_ppe(x))


# ── inspections ─────────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def inspections(request):
    entity_id = _entity(request)
    if request.method == "POST":
        d = request.data
        x = insp.plan(actor=request.user, entity_id=entity_id,
                      site=_ref(m.Site, entity_id, d.get("site_id"), "site_id", required=True),
                      zone=_ref(m.Zone, entity_id, d.get("zone_id"), "zone_id"),
                      template=_ref(m.InspectionTemplate, entity_id, d.get("template_id"), "template_id", True),
                      planned_on=_date(d.get("planned_on"), "planned_on"),
                      inspector_id=_user(d.get("inspector_id")))
        return Response(_inspection(x), status=status.HTTP_201_CREATED)
    require(request.user, perms.VIEW, entity_id)
    qs = m.Inspection.objects.filter(entity_id=entity_id).select_related("site", "zone", "template", "inspector")
    if request.query_params.get("status"):
        qs = qs.filter(status=request.query_params["status"])
    return Response([{**_inspection(x), "attachments": _files(request.user, x.attachments.all())}
                     for x in qs[:300]])


@api_view(["POST"])
def inspection_action(request, pk, action):
    x = _owned(m.Inspection, request, pk)
    d = request.data
    if action == "record":
        answers = d.get("answers")
        if answers is None:   # form posts: answer_<code>
            answers = {it["code"]: d.get(f"answer_{it['code']}") for it in x.template.items}
        insp.record(actor=request.user, inspection=x, answers=answers, notes=str(d.get("notes", "")),
                    done_on=_date(d.get("done_on"), "done_on", False))
    elif action == "cancel":
        insp.cancel(actor=request.user, inspection=x)
    elif action == "action":
        act.add_action(actor=request.user, entity_id=x.entity_id, inspection=x,
                       **{**_action_args(d), "kind": str(d.get("kind") or "preventive")})
    else:
        raise NotFound(action)
    x.refresh_from_db()
    return Response(_inspection(x))


# ── permits ─────────────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def permits(request):
    entity_id = _entity(request)
    if request.method == "POST":
        d = request.data
        raw = d.getlist("worker_ids") if hasattr(d, "getlist") else d.get("worker_ids") or []
        workers = [_ref(Employee, entity_id, w, "worker_ids") for w in raw if w]
        p = pmt.request_permit(actor=request.user, entity_id=entity_id,
                               ptype=_ref(m.PermitType, entity_id, d.get("ptype_id"), "ptype_id", required=True),
                               site=_ref(m.Site, entity_id, d.get("site_id"), "site_id", required=True),
                               zone=_ref(m.Zone, entity_id, d.get("zone_id"), "zone_id"),
                               work=str(d.get("work", "")), contractor=str(d.get("contractor", "")),
                               valid_from=_when(d.get("valid_from"), "valid_from"),
                               valid_to=_when(d.get("valid_to"), "valid_to"), workers=workers)
        return Response(_permit(p, request.user), status=status.HTTP_201_CREATED)
    require(request.user, perms.VIEW, entity_id)
    qs = m.WorkPermit.objects.filter(entity_id=entity_id).select_related(
        "ptype", "site", "zone", "requested_by", "approved_by").prefetch_related("workers")
    if request.query_params.get("status"):
        qs = qs.filter(status=request.query_params["status"])
    return Response([_permit(p, request.user) for p in qs[:300]])


@api_view(["POST"])
def permit_action(request, pk, action):
    p = _owned(m.WorkPermit, request, pk)
    d = request.data
    if action == "approve":
        checks = d.getlist("precautions") if hasattr(d, "getlist") else d.get("precautions") or []
        pmt.approve(actor=request.user, permit=p, precautions=list(checks))
    elif action == "reject":
        pmt.reject(actor=request.user, permit=p, reason=str(d.get("reason", "")))
    elif action == "close":
        pmt.close(actor=request.user, permit=p, note=str(d.get("note", "")))
    elif action == "cancel":
        pmt.cancel(actor=request.user, permit=p)
    else:
        raise NotFound(action)
    p.refresh_from_db()
    return Response(_permit(p, request.user))


# ── configuration ───────────────────────────────────────────────────────────────────────────
@api_view(["GET", "PATCH"])
def config(request):
    entity_id = _entity(request)
    if request.method == "PATCH":
        key = request.data.get("key")
        if key not in specs("ohs"):
            raise ValidationError({"key": _("Unknown parameter.")})
        set_setting("ohs", key, request.data.get("value"), actor=request.user, target_id=entity_id)
    if not (can(request.user, perms.MANAGE_REFERENCE, entity_id) or can(request.user, perms.ADMIN, entity_id)
            or can(request.user, perms.MANAGE, entity_id)):
        raise PermissionDenied(perms.ADMIN)
    entity = Entity.objects.get(pk=entity_id)
    today = timezone.localdate()
    return Response({
        "checks": [{"code": c.code, "label": str(c.label), "ok": c.ok, "blocking": c.blocking,
                    "message": str(c.message), "fix": c.fix} for c in configuration.status("ohs", entity_id)],
        "settings": [{"key": k, "code": sp.code, "label": sp.label, "type": sp.type, "section": sp.section,
                      "value": resolve("ohs", k, entity=entity_id).value} for k, sp in specs("ohs").items()],
        "next_incident": sequences.preview(name="ohs.incident", entity=entity, on=today,
                                           pattern=setting("numbering.incident_pattern", entity_id)),
        "admin": can(request.user, perms.ADMIN, entity_id),
        "reference": can(request.user, perms.MANAGE_REFERENCE, entity_id),
    })


@api_view(["POST"])
def install_defaults(request):
    entity_id = _entity(request)
    require(request.user, perms.ADMIN, entity_id)
    return Response(defaults.install(entity_id))


# ── attachments (F16) and the PDF register (R01) ─────────────────────────────────────────────
_TARGETS = {"incidents": m.Incident, "hazards": m.Hazard, "inspections": m.Inspection}


@api_view(["POST"])
def attachments_add(request, kind, pk):
    model = _TARGETS.get(kind)
    if model is None:
        raise NotFound(kind)
    target = _owned(model, request, pk)
    x = att.add(actor=request.user, target=target, upload=request.FILES.get("file"),
                title=str(request.data.get("title", "")),
                medical=str(request.data.get("medical", "")).lower() in ("1", "true", "on"))
    return Response({"id": str(x.id), "title": x.title}, status=status.HTTP_201_CREATED)


@api_view(["GET", "DELETE"])
def attachment(request, pk):
    x = _owned(m.Attachment, request, pk)
    if request.method == "DELETE":
        att.remove(actor=request.user, attachment=x)
        return Response(status=status.HTTP_204_NO_CONTENT)
    if not att.can_read(request.user, x):
        raise PermissionDenied(perms.VIEW_MEDICAL if x.medical else perms.VIEW)
    return FileResponse(x.file.open("rb"), as_attachment=False, filename=x.title,
                        content_type=x.content_type or "application/octet-stream")


@api_view(["GET"])
def hazards_pdf(request):
    entity_id = _entity(request)
    require(request.user, perms.VIEW, entity_id)
    site_id = request.query_params.get("site") or None
    site = m.Site.objects.filter(pk=site_id, entity_id=entity_id).first() if site_id else None
    data = register_pdf(Entity.objects.get(pk=entity_id), risks.register(entity_id, site_id),
                        site.name if site else "")
    resp = HttpResponse(data, content_type="application/pdf")
    resp["Content-Disposition"] = 'inline; filename="document-unique.pdf"'
    return resp
