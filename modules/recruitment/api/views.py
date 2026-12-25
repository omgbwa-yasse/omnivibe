"""REST API of module 34 (thin views: rights and rules live in the services)."""
from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from modules.hr import interface as hr
from modules.hr.models import ContractType, EmployeeType, Job
from omni.core import configuration, sequences
from omni.core.models import Assignment, Entity, Unit
from omni.core.permissions import PermissionDenied, accessible_entities, scopes
from omni.core.settings import resolve, set_setting, specs

from .. import defaults
from .. import models as m
from .. import permissions as perms
from ..guards import DeletionRefused
from ..pdf import offer_letter_pdf
from ..services import applications as apps
from ..services import candidates as cands
from ..services import evaluations as evals
from ..services import interviews as ivs
from ..services import messages as msgs
from ..services import offers as offers_svc
from ..services import openings as ops
from ..services import reports
from ..services import requisitions as reqs
from ..services.common import can, can_manage_opening, has_any, is_recruiter, require, require_opening, visible_openings
from ..settings import setting
from . import serializers as s


# ── helpers ─────────────────────────────────────────────────────────────────────────────────
def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data.get("entity_id") if request.method != "GET" else None)
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise NotFound("entity")
    return int(raw)


def _owned(model, request, pk, field="entity_id", **kw):
    ids = list(accessible_entities(request.user).values_list("pk", flat=True))
    return get_object_or_404(model, pk=pk, **{f"{field}__in": ids}, **kw)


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
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as exc:
        raise ValidationError({field: _("Invalid date.")}) from exc


def _int(value, field: str) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError({field: _("Invalid number.")}) from exc


def _dec(value, field: str) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value).replace(",", ".").replace(" ", ""))
    except Exception as exc:  # noqa: BLE001
        raise ValidationError({field: _("Invalid amount.")}) from exc


def _bool(value) -> bool:
    return value in (True, "true", "1", "on", 1)


def _users(entity_id: int, ids) -> list[int]:
    try:
        ids = [int(i) for i in (ids or []) if str(i).strip()]
    except (TypeError, ValueError) as exc:
        raise ValidationError({"panel": _("Unknown value.")}) from exc
    ok = set(Assignment.objects.filter(user_id__in=ids, position__unit__entity_id=entity_id).values_list(
        "user_id", flat=True))
    if set(ids) - ok:
        raise ValidationError({"panel": _("Choose people of this entity.")})
    return ids


def _csv(data: dict, name: str) -> HttpResponse:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(data["columns"])
    for r in data["rows"]:
        w.writerow([r.get(c, "") for c in data["columns"]])
    resp = HttpResponse("\ufeff" + buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{name}"'
    return resp


def _application(request, pk) -> m.Application:
    a = _owned(m.Application.objects.select_related("opening", "candidate", "stage"), request, pk)
    require_opening(request.user, a.opening)
    return a


# ── home ────────────────────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def me(request):
    entity_id = _entity(request)
    u = request.user
    e = hr.employee_for_user(u.pk, entity_id)
    to_evaluate = m.Application.objects.filter(
        entity_id=entity_id, status="open", interviews__panelists__user=u, interviews__status="done").exclude(
        evaluations__evaluator=u, evaluations__submitted_at__isnull=False).distinct()
    approve_offer = can(u, perms.APPROVE_OFFER, entity_id)
    return Response({
        "employee": {"id": str(e.pk), "name": e.full_name} if e else None,
        "rights": {"manage": is_recruiter(u, entity_id),
                   "request": has_any(u, perms.REQUEST, entity_id) or is_recruiter(u, entity_id),
                   "approve_requisition": can(u, perms.APPROVE_REQUISITION, entity_id),
                   "approve_offer": approve_offer, "hire": can(u, perms.HIRE, entity_id),
                   "report": can(u, perms.REPORT, entity_id),
                   "reference": can(u, perms.MANAGE_REFERENCE, entity_id), "admin": can(u, perms.ADMIN, entity_id)},
        "to_evaluate": [s.application(a) for a in to_evaluate.select_related("opening", "candidate", "stage",
                                                                             "source")[:50]],
        "offers_to_approve": [{**s.offer(o), "application_id": str(o.application_id),
                               "candidate": o.application.candidate.full_name}
                              for o in m.JobOffer.objects.filter(entity_id=entity_id, status="pending_approval")
                              .exclude(created_by=u).select_related("application__candidate")]
        if approve_offer else [],
        "interviews": [{**s.interview(i), "application_id": str(i.application_id),
                        "candidate": i.application.candidate.full_name, "opening": i.application.opening.title}
                       for i in m.Interview.objects.filter(entity_id=entity_id, status="planned",
                                                           panelists__user=u).select_related(
                           "application__candidate", "application__opening")[:30]],
    })


# ── requisitions ────────────────────────────────────────────────────────────────────────────
def _req_data(request, entity_id) -> dict:
    from modules.hr.models import Employee
    d = request.data
    out = {}
    refs = (("job", Job, True), ("unit", Unit, True), ("reason", m.RequisitionReason, True),
            ("replaced_employee", Employee, False))
    for f, model, req in refs:
        if f"{f}_id" in d:
            out[f] = _ref(model, entity_id, d.get(f"{f}_id"), f"{f}_id", required=req)
    for f in ("contract_kind", "justification", "currency"):
        if f in d:
            out[f] = d.get(f) or ""
    if "headcount" in d:
        out["headcount"] = _int(d.get("headcount"), "headcount") or 1
    if "salary" in d:
        out["salary"] = _dec(d.get("salary"), "salary")
    if "wanted_on" in d:
        out["wanted_on"] = _date(d.get("wanted_on"), "wanted_on", required=False)
    if "out_of_plan" in d:
        out["out_of_plan"] = _bool(d.get("out_of_plan"))
    return out


@api_view(["GET", "POST"])
def requisitions(request):
    entity_id = _entity(request)
    u = request.user
    if request.method == "POST":
        r = reqs.save_requisition(actor=u, entity_id=entity_id, data=_req_data(request, entity_id))
        return Response(s.requisition(r), status=status.HTTP_201_CREATED)
    qs = m.Requisition.objects.filter(entity_id=entity_id).select_related(
        "job", "unit", "reason", "requested_by", "validated_by", "decided_by")
    if not (is_recruiter(u, entity_id) or can(u, perms.APPROVE_REQUISITION, entity_id)
            or can(u, perms.VIEW, entity_id)):
        units = [sc.unit_id for sc in scopes(u, perms.REQUEST) if sc.entity_id == entity_id and not sc.deny]
        qs = qs.filter(Q(requested_by=u) | Q(unit_id__in=[x for x in units if x]))
    if st := request.query_params.get("status"):
        qs = qs.filter(status=st)
    return Response([s.requisition(r) for r in qs[:300]])


@api_view(["PATCH", "DELETE"])
def requisition_detail(request, pk):
    r = _owned(m.Requisition, request, pk)
    if request.method == "DELETE":
        if r.status != "draft" or not (r.requested_by_id == request.user.pk
                                       or is_recruiter(request.user, r.entity_id)):
            raise PermissionDenied(perms.REQUEST)
        r.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    r = reqs.save_requisition(actor=request.user, entity_id=r.entity_id, data=_req_data(request, r.entity_id),
                              requisition=r)
    return Response(s.requisition(r))


@api_view(["POST"])
def requisition_action(request, pk, action):
    r = _owned(m.Requisition, request, pk)
    r = reqs.requisition_action(actor=request.user, requisition=r, action=action,
                                note=request.data.get("note") or "")
    return Response(s.requisition(r))


# ── openings ────────────────────────────────────────────────────────────────────────────────
def _opening_data(request, entity_id) -> dict:
    d = request.data
    out = {}
    for f in ("title", "contract_kind", "location", "description", "profile", "salary_shown"):
        if f in d:
            out[f] = d.get(f) or ""
    for f, model, req in (("job", Job, True), ("unit", Unit, True), ("scorecard", m.Scorecard, False)):
        if f"{f}_id" in d:
            out[f] = _ref(model, entity_id, d.get(f"{f}_id"), f"{f}_id", required=req)
    if "deadline" in d:
        out["deadline"] = _date(d.get("deadline"), "deadline", required=False)
    if "headcount" in d:
        out["headcount"] = _int(d.get("headcount"), "headcount") or 1
    if "internal" in d:
        out["internal"] = _bool(d.get("internal"))
    if "recruiter_id" in d:
        out["recruiter_id"] = _users(entity_id, [d.get("recruiter_id")])[0] if d.get("recruiter_id") else None
    return out


@api_view(["GET", "POST"])
def openings(request):
    entity_id = _entity(request)
    u = request.user
    if request.method == "POST":
        template = _ref(m.PipelineTemplate, entity_id, request.data.get("template_id"), "template_id",
                        required=True)
        requisition = _ref(m.Requisition, entity_id, request.data.get("requisition_id"), "requisition_id")
        panel = _users(entity_id, request.data.get("panel") or []) if "panel" in request.data else None
        data = _opening_data(request, entity_id)
        if "scorecard" not in data:
            data["scorecard"] = m.Scorecard.objects.filter(entity_id=entity_id, is_active=True).first()
        o = ops.create_opening(actor=u, entity_id=entity_id, data=data, template=template, requisition=requisition,
                               panel=panel)
        return Response(s.opening(o), status=status.HTTP_201_CREATED)
    qs = visible_openings(u, entity_id).select_related("job", "unit", "recruiter").prefetch_related("panel")
    if st := request.query_params.get("status"):
        qs = qs.filter(status=st)
    return Response([s.opening(o, counts=True) for o in qs[:300]])


@api_view(["GET", "PATCH", "DELETE"])
def opening_detail(request, pk):
    o = _owned(m.Opening.objects.select_related("job", "unit", "recruiter"), request, pk)
    require_opening(request.user, o)
    if request.method == "DELETE":
        if not can_manage_opening(request.user, o):
            raise PermissionDenied(perms.MANAGE)
        try:
            o.delete()
        except DeletionRefused as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        panel = _users(o.entity_id, request.data.get("panel") or []) if "panel" in request.data else None
        o = ops.update_opening(actor=request.user, opening=o, data=_opening_data(request, o.entity_id), panel=panel)
    qs = o.applications.select_related("candidate", "stage", "source", "opening")
    if not _bool(request.query_params.get("closed")):
        qs = qs.filter(status="open")
    return Response({**s.opening(o, counts=True), "stages": [s.stage(x) for x in o.stages.all()],
                     "applications": [s.application(a) for a in qs[:1000]],
                     "can_manage": bool(can_manage_opening(request.user, o))})


@api_view(["POST"])
def opening_action(request, pk, action):
    o = _owned(m.Opening, request, pk)
    return Response(s.opening(ops.opening_action(actor=request.user, opening=o, action=action)))


def _candidate_from(request, entity_id) -> m.Candidate:
    d = request.data
    if d.get("candidate_id"):
        return _ref(m.Candidate, entity_id, d.get("candidate_id"), "candidate_id")
    data = {f: d.get(f) or "" for f in ("last_name", "first_names", "email", "phone", "city")}
    return cands.save_candidate(actor=request.user, entity_id=entity_id, data=data,
                                confirm_not_duplicate=d.get("confirm_not_duplicate") or "")


@api_view(["POST"])
def opening_apply(request, pk):
    o = _owned(m.Opening, request, pk)
    c = _candidate_from(request, o.entity_id)
    a = apps.apply(actor=request.user, opening=o, candidate=c,
                   source=_ref(m.Source, o.entity_id, request.data.get("source_id"), "source_id"))
    return Response(s.application(a), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def opening_refer(request, pk):
    o = _owned(m.Opening, request, pk)
    data = {f: request.data.get(f) or "" for f in ("last_name", "first_names", "email", "phone", "city")}
    a = apps.refer(actor=request.user, opening=o, data=data, note=request.data.get("note") or "")
    return Response({"id": str(a.pk)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def opening_internal(request, pk):
    o = _owned(m.Opening, request, pk)
    a = apps.apply_internal(actor=request.user, opening=o)
    return Response({"id": str(a.pk)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def opening_import(request, pk):
    o = _owned(m.Opening, request, pk)
    f = request.FILES.get("file")
    if f is None:
        raise ValidationError({"file": _("Choose a file.")})
    content = f.read().decode("utf-8-sig", errors="replace")
    return Response(apps.import_csv(actor=request.user, opening=o, content=content,
                                    simulate=not _bool(request.data.get("confirm"))))


@api_view(["GET"])
def internal(request):
    """F04 — internal openings, openings to refer someone to, and the employee's own internal applications."""
    entity_id = _entity(request)
    e = hr.employee_for_user(request.user.pk, entity_id)
    if e is None:
        return Response({"employee": False, "openings": [], "referable": [], "applications": []})
    published = m.Opening.objects.filter(entity_id=entity_id, status="published").select_related(
        "job", "unit", "recruiter").prefetch_related("panel")
    mine = m.Application.objects.filter(candidate__employee=e).select_related("opening")
    return Response({"employee": True, "openings": [s.opening(o) for o in published.filter(internal=True)],
                     "referable": [{"id": str(o.pk), "title": o.title, "number": o.number} for o in published],
                     "applications": [{"id": str(a.pk), "opening": a.opening.title, "status": a.status,
                                       "status_label": a.get_status_display(), "created_at": a.created_at}
                                      for a in mine]})


# ── candidates ──────────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def candidates(request):
    entity_id = _entity(request)
    require(request.user, perms.MANAGE, entity_id)
    if request.method == "POST":
        return Response(s.candidate(_candidate_from(request, entity_id)), status=status.HTTP_201_CREATED)
    qs = m.Candidate.objects.filter(entity_id=entity_id, anonymized_at__isnull=True)
    if q := (request.query_params.get("q") or "").strip():
        qs = qs.filter(Q(last_name__icontains=q) | Q(first_names__icontains=q) | Q(email__icontains=q)
                       | Q(phone__icontains=q) | Q(notes__icontains=q) | Q(city__icontains=q))
    if pool := request.query_params.get("pool"):
        qs = qs.filter(pools__pool_id=pool)
    return Response([s.candidate(c) for c in qs.order_by("-last_activity_at")[:200]])


@api_view(["GET", "PATCH"])
def candidate_detail(request, pk):
    c = _owned(m.Candidate, request, pk)
    require(request.user, perms.MANAGE, c.entity_id)
    if request.method == "PATCH":
        data = {f: request.data.get(f) for f in cands.FIELDS if f in request.data}
        c = cands.save_candidate(actor=request.user, entity_id=c.entity_id, data=data, candidate=c,
                                 confirm_not_duplicate=request.data.get("confirm_not_duplicate") or "")
    return Response(s.candidate(c, full=True))


@api_view(["POST"])
def candidate_documents(request, pk):
    c = _owned(m.Candidate, request, pk)
    f = request.FILES.get("file")
    if f is None:
        raise ValidationError({"file": _("Choose a file.")})
    d = cands.add_document(actor=request.user, candidate=c, upload=f, kind=request.data.get("kind") or "cv")
    return Response({"id": str(d.pk), "name": d.name}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def document(request, pk):
    d = _owned(m.CandidateDocument, request, pk)
    require(request.user, perms.MANAGE, d.entity_id)
    cands.log_document_view(actor=request.user, document=d)
    return FileResponse(d.file.open("rb"), as_attachment=False, filename=d.name)


@api_view(["POST"])
def candidate_consent(request, pk):
    c = _owned(m.Candidate, request, pk)
    scope = request.data.get("scope") or "application"
    if scope not in m.Consent.Scope.values:
        raise ValidationError({"scope": _("Unknown value.")})
    cands.add_consent(actor=request.user, candidate=c, scope=scope, origin=request.data.get("origin") or "entry",
                      text=request.data.get("text") or "")
    return Response(s.candidate(c, full=True))


@api_view(["POST"])
def candidate_pool(request, pk):
    c = _owned(m.Candidate, request, pk)
    pool = _ref(m.TalentPool, c.entity_id, request.data.get("pool_id"), "pool_id", required=True)
    cands.add_to_pool(actor=request.user, pool=pool, candidate=c, note=request.data.get("note") or "")
    return Response(s.candidate(c, full=True))


@api_view(["GET"])
def candidate_export(request, pk):
    c = _owned(m.Candidate, request, pk)
    return Response(cands.export(actor=request.user, candidate=c))


@api_view(["POST"])
def candidate_message(request, pk):
    c = _owned(m.Candidate, request, pk)
    require(request.user, perms.MANAGE, c.entity_id)
    tpl = _ref(m.MessageTemplate, c.entity_id, request.data.get("template_id"), "template_id")
    a = _ref(m.Application, c.entity_id, request.data.get("application_id"), "application_id")
    msg = msgs.send(actor=request.user, candidate=c, application=a, template=tpl,
                    subject=request.data.get("subject") or "", body=request.data.get("body") or "")
    return Response(s.message(msg), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def message_sent(request, pk):
    x = _owned(m.CandidateMessage, request, pk)
    require(request.user, perms.MANAGE, x.entity_id)
    return Response(s.message(msgs.mark_sent(actor=request.user, message=x)))


# ── applications ────────────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def application_detail(request, pk):
    a = _application(request, pk)
    u = request.user
    manage = bool(can_manage_opening(u, a.opening))
    out = {**s.application(a), "can_manage": manage, "can_hire": can(u, perms.HIRE, a.entity_id),
           "can_approve_offer": can(u, perms.APPROVE_OFFER, a.entity_id),
           "stages": [s.stage(x) for x in a.opening.stages.all()],
           "moves": [{"from": mv.from_stage.name if mv.from_stage_id else None,
                      "to": mv.to_stage.name if mv.to_stage_id else None, "status": mv.status,
                      "comment": mv.comment, "by": s._user(mv.by), "at": mv.at}
                     for mv in a.moves.select_related("from_stage", "to_stage", "by")],
           "interviews": [s.interview(i) for i in a.interviews.all()],
           "scorecard": s.scorecard(a.opening.scorecard) if a.opening.scorecard_id else None,
           "evaluations": None}
    if manage:
        out["candidate_detail"] = s.candidate(a.candidate, full=True)
        out["comments"] = [{"text": c.text, "by": s._user(c.created_by), "at": c.created_at}
                           for c in a.comments.select_related("created_by")]
        out["offers"] = [s.offer(o) for o in a.offers.select_related("approved_by")]
    else:
        out["candidate_detail"] = {"name": a.candidate.full_name, "city": a.candidate.city, "documents": []}
        out["comments"], out["offers"] = [], []
    if evals.may_evaluate(u, a):
        sm = evals.summary(actor=u, application=a)
        out["evaluations"] = {"mine": s.evaluation(sm["mine"]) if sm["mine"] else None,
                              "shown": [s.evaluation(e) for e in sm["shown"]], "hidden": sm["hidden"],
                              "average": sm["average"]}
    return Response(out)


def _interview(request, a: m.Application, tpl):
    d = request.data
    try:
        starts_at = dt.datetime.fromisoformat(str(d.get("starts_at")))
    except ValueError as exc:
        raise ValidationError({"starts_at": _("Invalid date.")}) from exc
    if timezone.is_naive(starts_at):
        starts_at = timezone.make_aware(starts_at)
    panel = _users(a.entity_id, d.get("panel")) if d.get("panel") else None
    iv, busy = ivs.plan(actor=request.user, application=a, starts_at=starts_at,
                        minutes=_int(d.get("minutes"), "minutes") or 45, mode=d.get("mode") or "onsite",
                        place=d.get("place") or "", panel=panel, invite=tpl)
    return Response({**s.interview(iv), "busy": busy}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def application_action(request, pk, action):
    a = _application(request, pk)
    u, d, eid = request.user, request.data, a.entity_id
    tpl = _ref(m.MessageTemplate, eid, d.get("template_id"), "template_id")
    if action == "interview":
        return _interview(request, a, tpl)
    if action == "evaluate":
        iv = _ref(m.Interview, eid, d.get("interview_id"), "interview_id")
        ev = evals.evaluate(actor=u, application=a, scores=d.get("scores") or {},
                            recommendation=d.get("recommendation") or "", comment=d.get("comment") or "",
                            submit=_bool(d.get("submit")), interview=iv)
        return Response(s.evaluation(ev))
    if action == "offer":
        o = offers_svc.save_offer(actor=u, application=a, data=_offer_data(request))
        return Response(s.offer(o), status=status.HTTP_201_CREATED)
    if action == "move":
        stage = get_object_or_404(m.OpeningStage, pk=d.get("stage_id"), opening=a.opening)
        a = apps.move(actor=u, application=a, stage=stage, comment=d.get("comment") or "")
    elif action == "reject":
        reason = _ref(m.RejectionReason, eid, d.get("reason_id"), "reason_id", required=True)
        a = apps.reject(actor=u, application=a, reason=reason, template=tpl, subject=d.get("subject") or "",
                        body=d.get("body") or "", comment=d.get("comment") or "")
        if d.get("pool_id"):
            cands.add_to_pool(actor=u, pool=_ref(m.TalentPool, eid, d.get("pool_id"), "pool_id"),
                              candidate=a.candidate)
    elif action == "withdraw":
        a = apps.withdraw(actor=u, application=a, reason=_ref(m.RejectionReason, eid, d.get("reason_id"),
                                                              "reason_id"), comment=d.get("comment") or "")
    elif action == "reopen":
        a = apps.reopen(actor=u, application=a, comment=d.get("comment") or "")
    elif action == "transfer":
        a = apps.transfer(actor=u, application=a,
                          opening=_ref(m.Opening, eid, d.get("opening_id"), "opening_id", required=True))
    elif action == "comment":
        apps.comment(actor=u, application=a, text=d.get("text") or "")
    else:
        raise NotFound(action)
    a.refresh_from_db()
    return Response(s.application(a))


@api_view(["POST"])
def applications_bulk(request):
    entity_id = _entity(request)
    d = request.data
    ids = [str(i) for i in d.get("ids") or []]
    items = list(m.Application.objects.filter(pk__in=ids, entity_id=entity_id).select_related("opening"))
    if len(items) != len(set(ids)):
        raise ValidationError({"ids": _("Unknown value.")})
    stage = None
    if d.get("stage_id"):
        stage = get_object_or_404(m.OpeningStage, pk=d.get("stage_id"), opening__entity_id=entity_id)
    n = apps.bulk(actor=request.user, applications=items, action=d.get("action") or "", stage=stage,
                  reason=_ref(m.RejectionReason, entity_id, d.get("reason_id"), "reason_id"),
                  template=_ref(m.MessageTemplate, entity_id, d.get("template_id"), "template_id"))
    return Response({"done": n})


# ── interviews ──────────────────────────────────────────────────────────────────────────────
@api_view(["POST"])
def interview_action(request, pk, action):
    iv = _owned(m.Interview, request, pk)
    iv = ivs.interview_action(actor=request.user, interview=iv, action=action,
                              report=request.data.get("report") or "")
    return Response(s.interview(iv))


@api_view(["GET"])
def interview_ics(request, pk):
    iv = _owned(m.Interview.objects.select_related("application__candidate", "application__opening"), request, pk)
    require_opening(request.user, iv.application.opening)
    resp = HttpResponse(ivs.ics(iv), content_type="text/calendar; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="entretien-{str(iv.pk)[:8]}.ics"'
    return resp


# ── offers ──────────────────────────────────────────────────────────────────────────────────
def _offer_data(request) -> dict:
    d = request.data
    out = {}
    if "salary" in d:
        out["salary"] = _dec(d.get("salary"), "salary")
    for f in ("currency", "contract_type_code", "benefits", "note"):
        if f in d:
            out[f] = d.get(f) or ""
    for f in ("start_on", "ends_on", "respond_by"):
        if f in d:
            out[f] = _date(d.get(f), f, required=f == "start_on")
    if "probation_months" in d:
        out["probation_months"] = _int(d.get("probation_months"), "probation_months")
    return out


@api_view(["PATCH"])
def offer_detail(request, pk):
    o = _owned(m.JobOffer.objects.select_related("application__opening"), request, pk)
    o = offers_svc.save_offer(actor=request.user, application=o.application, data=_offer_data(request), offer=o)
    return Response(s.offer(o))


@api_view(["POST"])
def offer_action(request, pk, action):
    o = _owned(m.JobOffer, request, pk)
    d = request.data
    if action == "hire":
        etype = _ref(EmployeeType, o.entity_id, d.get("employee_type_id"), "employee_type_id", required=True)
        person = {"sex": d.get("sex") or "", "birth_date": _date(d.get("birth_date"), "birth_date"),
                  "nationality": (d.get("nationality") or "").upper(), "employee_type_id": etype.pk,
                  "confirm_not_duplicate": d.get("confirm_not_duplicate") or ""}
        result = offers_svc.hire(actor=request.user, offer=o, person=person,
                                 weekly_hours=_dec(d.get("weekly_hours"), "weekly_hours") or Decimal("40"),
                                 contract_type=d.get("contract_type") or "",
                                 probation_end=_date(d.get("probation_end"), "probation_end", required=False))
        return Response(result)
    tpl = _ref(m.MessageTemplate, o.entity_id, d.get("template_id"), "template_id")
    o = offers_svc.offer_action(actor=request.user, offer=o, action=action, note=d.get("note") or "", template=tpl)
    return Response(s.offer(o))


@api_view(["GET"])
def offer_pdf(request, pk):
    o = _owned(m.JobOffer.objects.select_related("application__opening__unit", "application__candidate", "entity"),
               request, pk)
    if not can_manage_opening(request.user, o.application.opening):
        raise PermissionDenied(perms.MANAGE)
    resp = HttpResponse(offer_letter_pdf(o), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="proposition-{o.application.opening.number}.pdf"'
    return resp


@api_view(["GET"])
def hire_form(request):
    """Lists for the hire form (F15): employee types and contract types of module 31."""
    entity_id = _entity(request)
    require(request.user, perms.HIRE, entity_id)
    return Response({
        "employee_types": [{"id": str(t.pk), "name": t.name}
                           for t in EmployeeType.objects.filter(entity_id=entity_id, is_active=True)],
        "contract_types": [{"code": t.code, "name": t.name, "kind": t.kind}
                           for t in ContractType.objects.filter(entity_id=entity_id, is_active=True)]})


# ── lists and reference data ────────────────────────────────────────────────────────────────
REFERENCES = {"reasons": m.RequisitionReason, "sources": m.Source, "rejections": m.RejectionReason,
              "templates": m.MessageTemplate, "pools": m.TalentPool}
EXTRA = {"reasons": ("replacement",), "sources": ("unit_cost",), "rejections": ("side",),
         "templates": ("subject", "body"), "pools": ("description",)}


@api_view(["GET"])
def lists(request):
    """Every list the screens need, in one call."""
    entity_id = _entity(request)
    u = request.user
    if not (has_any(u, perms.REQUEST, entity_id) or has_any(u, perms.EVALUATE, entity_id)
            or can(u, perms.VIEW, entity_id) or is_recruiter(u, entity_id)
            or can(u, perms.MANAGE_REFERENCE, entity_id) or visible_openings(u, entity_id).exists()):
        raise PermissionDenied(perms.VIEW)
    out = {k: [s.ref(x) for x in model.objects.filter(entity_id=entity_id)] for k, model in REFERENCES.items()}
    out["pipelines"] = [s.pipeline(t) for t in m.PipelineTemplate.objects.filter(entity_id=entity_id)
                        .prefetch_related("stages")]
    out["scorecards"] = [s.scorecard(c) for c in m.Scorecard.objects.filter(entity_id=entity_id)
                         .prefetch_related("criteria")]
    out["jobs"] = [{"id": str(j.pk), "name": j.name} for j in Job.objects.filter(entity_id=entity_id,
                                                                                is_active=True)]
    out["units"] = [{"id": x.pk, "name": x.name} for x in Unit.objects.filter(entity_id=entity_id)]
    users = {a.user_id: a.user for a in Assignment.objects.filter(position__unit__entity_id=entity_id)
             .select_related("user")}
    out["people"] = sorted([{"id": k, "name": s._user(v)} for k, v in users.items()], key=lambda x: x["name"])
    out["openings"] = [{"id": str(o.pk), "title": o.title, "number": o.number}
                       for o in m.Opening.objects.filter(entity_id=entity_id, status__in=m.Opening.OPEN)]
    return Response(out)


@api_view(["POST"])
def reference(request, kind):
    entity_id = _entity(request)
    require(request.user, perms.MANAGE_REFERENCE, entity_id)
    d = request.data
    if kind == "pipelines":
        t = _ref(m.PipelineTemplate, entity_id, d.get("id"), "id") if d.get("id") else None
        t = ops.save_pipeline(actor=request.user, entity_id=entity_id, code=(d.get("code") or "").upper(),
                              name=d.get("name") or "", stages=d.get("stages") or [], template=t)
        return Response(s.pipeline(t))
    if kind == "scorecards":
        c = _ref(m.Scorecard, entity_id, d.get("id"), "id") if d.get("id") else None
        c, warnings = evals.save_scorecard(actor=request.user, entity_id=entity_id,
                                           code=(d.get("code") or "").upper(), name=d.get("name") or "",
                                           criteria=d.get("criteria") or [], scorecard=c)
        return Response({**s.scorecard(c), "warnings": warnings})
    model = REFERENCES.get(kind)
    if model is None:
        raise NotFound(kind)
    if d.get("id"):
        obj = _ref(model, entity_id, d.get("id"), "id")
    else:
        obj = model(entity_id=entity_id, created_by=request.user, code=(d.get("code") or "").strip().upper())
        if not obj.code or model.objects.filter(entity_id=entity_id, code=obj.code).exists():
            raise ValidationError({"code": _("This code is missing or already used.")})
    for f in ("name",) + EXTRA[kind]:
        if f in d:
            v = d.get(f)
            if f == "replacement":
                v = _bool(v)
            elif f == "unit_cost":
                v = _dec(v, f) or Decimal("0")
            setattr(obj, f, v or ("" if isinstance(v, str) else v))
    if "is_active" in d:
        obj.is_active = _bool(d.get("is_active"))
    if not (obj.name or "").strip():
        raise ValidationError({"name": _("This field is required.")})
    obj.updated_by = request.user
    obj.save()
    return Response(s.ref(obj))


# ── reports and configuration ───────────────────────────────────────────────────────────────
@api_view(["GET"])
def report(request, name):
    entity_id = _entity(request)
    require(request.user, perms.REPORT, entity_id)
    if name not in reports.REPORTS:
        raise NotFound(name)
    start = _date(request.query_params.get("start"), "start", required=False)
    end = _date(request.query_params.get("end"), "end", required=False)
    data = reports.run(name, entity_id, start, end)
    if request.query_params.get("as") == "csv":
        return _csv(data, f"recrutement-{name}.csv")
    return Response(data)


@api_view(["GET", "PATCH"])
def config(request):
    entity_id = _entity(request)
    if request.method == "PATCH":
        key = request.data.get("key")
        if key not in specs("recruitment"):
            raise ValidationError({"key": _("Unknown parameter.")})
        set_setting("recruitment", key, request.data.get("value"), actor=request.user, target_id=entity_id)
    if not (can(request.user, perms.ADMIN, entity_id) or can(request.user, perms.MANAGE_REFERENCE, entity_id)
            or is_recruiter(request.user, entity_id)):
        raise PermissionDenied(perms.ADMIN)
    entity = Entity.objects.get(pk=entity_id)
    today = timezone.localdate()
    return Response({
        "checks": [{"code": c.code, "label": str(c.label), "ok": c.ok, "blocking": c.blocking,
                    "message": str(c.message), "fix": c.fix}
                   for c in configuration.status("recruitment", entity_id)],
        "settings": [{"key": k, "code": sp.code, "label": sp.label, "type": sp.type, "section": sp.section,
                      "value": resolve("recruitment", k, entity=entity_id).value}
                     for k, sp in specs("recruitment").items()],
        "next_requisition": sequences.preview(name="recruitment_requisition", entity=entity, on=today,
                                              pattern=setting("numbering.requisition_pattern", entity_id)),
        "next_opening": sequences.preview(name="recruitment_opening", entity=entity, on=today,
                                          pattern=setting("numbering.opening_pattern", entity_id)),
        "admin": can(request.user, perms.ADMIN, entity_id),
        "reference": can(request.user, perms.MANAGE_REFERENCE, entity_id),
    })


@api_view(["POST"])
def install_defaults(request):
    entity_id = _entity(request)
    require(request.user, perms.ADMIN, entity_id)
    return Response(defaults.install(entity_id))
