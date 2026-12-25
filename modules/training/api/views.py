"""REST API of module 129 (thin views: rights and rules live in the services)."""
from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from modules.hr import interface as hr
from modules.hr.models import Employee, Job
from omni.core import audit, configuration, sequences
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, accessible_entities
from omni.core.settings import resolve, set_setting, specs

from .. import defaults
from .. import models as m
from .. import permissions as perms
from ..pdf import attendance_sheet_pdf, certificate_pdf
from ..services import development as dev
from ..services import evaluations as evals
from ..services import history as hist
from ..services import needs as needs_svc
from ..services import qualifications as quals
from ..services import reports
from ..services import sessions as sess
from ..services import skills as skills_svc
from ..services.common import can, can_on, can_see, has_any, is_officer, is_self, require, require_any
from ..settings import as_bool, setting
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


def _employee(entity_id: int, pk, field: str = "employee_id") -> Employee:
    return _ref(Employee, entity_id, pk, field, required=True)


def _date(value, field: str, required: bool = True) -> dt.date | None:
    if not value:
        if required:
            raise ValidationError({field: _("This field is required.")})
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as exc:
        raise ValidationError({field: _("Invalid date.")}) from exc


def _int(value, field: str, required: bool = False) -> int | None:
    if value in (None, ""):
        if required:
            raise ValidationError({field: _("This field is required.")})
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError({field: _("Invalid number.")}) from exc


def _dec(value, field: str) -> Decimal:
    try:
        return Decimal(str(value or 0).replace(",", "."))
    except Exception as exc:  # noqa: BLE001
        raise ValidationError({field: _("Invalid amount.")}) from exc


def _bool(value) -> bool:
    return value in (True, "true", "1", "on", 1)


def _csv(data: dict, name: str) -> HttpResponse:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(data["columns"])
    for r in data["rows"]:
        w.writerow([r.get(c, "") for c in data["columns"]])
    resp = HttpResponse("\ufeff" + buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{name}"'
    return resp


def _file(content: bytes, ctype: str, name: str) -> HttpResponse:
    resp = HttpResponse(content, content_type=ctype)
    resp["Content-Disposition"] = f'attachment; filename="{name}"'
    return resp


# ── F21 my space ────────────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def me(request):
    entity_id = _entity(request)
    e = hr.employee_for_user(request.user.pk, entity_id)
    officer = is_officer(request.user, entity_id)
    out = {"employee": None, "rights": {"manage": officer, "report": has_any(request.user, perms.REPORT, entity_id),
                                        "assess": has_any(request.user, perms.ASSESS, entity_id),
                                        "reference": can(request.user, perms.MANAGE_REFERENCE, entity_id),
                                        "admin": can(request.user, perms.ADMIN, entity_id)},
           "evaluations": [s.evaluation(ev) for ev in evals.pending_for(request.user, entity_id)]}
    if e is None:
        return Response(out)
    out["employee"] = {"id": str(e.pk), "name": e.full_name, "number": e.number,
                       "job": e.job.name if e.job_id else None}
    out["enrollments"] = [s.enrollment(en, with_session=True) for en in m.Enrollment.objects.filter(
        employee=e).exclude(status="withdrawn").select_related("session__course").order_by("-session__starts_on")]
    out["qualifications"] = [s.qualification(q) for q in e.qualifications.select_related("qtype")]
    out["skills"] = [s.employee_skill(x) for x in e.skills.select_related("skill__family")]
    out["gaps"] = skills_svc.gaps(e)
    out["needs"] = [s.need(n) for n in e.training_needs.select_related("course", "skill")[:50]]
    out["plans"] = [s.dev_plan(p) for p in e.development_plans.prefetch_related("actions")]
    if as_bool("catalog.visible_to_employees", entity_id):
        out["open_sessions"] = [s.session(x) for x in m.Session.objects.filter(
            entity_id=entity_id, status__in=("open", "confirmed"), course__visible=True,
            starts_on__gte=timezone.localdate()).select_related("course")[:50]]
    out["self_service"] = as_bool("enrollment.self_service", entity_id)
    return Response(out)


# ── F01–F05 skills ──────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def skills(request):
    entity_id = _entity(request)
    if request.method == "POST":
        require(request.user, perms.MANAGE_REFERENCE, entity_id)
        d = request.data
        family = _ref(m.SkillFamily, entity_id, d.get("family_id"), "family_id", required=True)
        code = (d.get("code") or "").strip().upper()
        if not code or not (d.get("name") or "").strip():
            raise ValidationError({"code": _("Code and name are required.")})
        if m.Skill.objects.filter(entity_id=entity_id, code=code).exists():
            raise ValidationError({"code": _("This code already exists.")})                    # RG01
        sk = m.Skill.objects.create(entity_id=entity_id, code=code, name=d["name"].strip(), family=family,
                                    description=d.get("description", ""), external_uri=d.get("external_uri", ""),
                                    created_by=request.user)
        return Response(s.skill(sk), status=status.HTTP_201_CREATED)
    require_any(request.user, perms.VIEW, entity_id)
    families = m.SkillFamily.objects.filter(entity_id=entity_id).select_related("scale")
    scales = m.SkillScale.objects.filter(entity_id=entity_id).prefetch_related("levels")
    return Response({
        "scales": [{"id": str(x.pk), "code": x.code, "name": x.name,
                    "levels": [{"rank": lv.rank, "name": lv.name} for lv in x.levels.all()]} for x in scales],
        "families": [{"id": str(f.pk), "code": f.code, "name": f.name, "scale_id": str(f.scale_id)} for f in families],
        "skills": [s.skill(x) for x in m.Skill.objects.filter(entity_id=entity_id).select_related("family")],
    })


@api_view(["PATCH"])
def skill_detail(request, pk):
    sk = _owned(m.Skill, request, pk)
    require(request.user, perms.MANAGE_REFERENCE, sk.entity_id)
    for f in ("name", "description", "external_uri"):
        if f in request.data:
            setattr(sk, f, request.data[f])
    if "is_active" in request.data:
        sk.is_active = _bool(request.data["is_active"])
    sk.full_clean()
    sk.save()
    return Response(s.skill(sk))


@api_view(["POST"])
def skills_import(request):
    entity_id = _entity(request)
    f = request.FILES.get("file")
    if f is None:
        raise ValidationError({"file": _("Choose a file.")})
    return Response(skills_svc.import_skills(actor=request.user, entity_id=entity_id, content=f.read(),
                                             dry_run=_bool(request.data.get("dry_run", True))))


@api_view(["GET", "POST"])
def jobs(request):
    """F03 — job profiles: GET lists them, POST sets one requirement (level null removes it)."""
    entity_id = _entity(request)
    if request.method == "POST":
        job = _ref(Job, entity_id, request.data.get("job_id"), "job_id", required=True)
        skill = _ref(m.Skill, entity_id, request.data.get("skill_id"), "skill_id", required=True)
        skills_svc.set_requirement(actor=request.user, job=job, skill=skill,
                                   level=_int(request.data.get("level"), "level"),
                                   critical=_bool(request.data.get("critical")))
        return Response({"ok": True})
    require_any(request.user, perms.VIEW, entity_id)
    out = []
    for j in Job.objects.filter(entity_id=entity_id, is_active=True).prefetch_related(
            "skill_requirements__skill", "required_qualifications"):
        out.append({"id": str(j.pk), "code": j.code, "name": j.name,
                    "requirements": [{"skill_id": str(r.skill_id), "skill": r.skill.name, "level": r.level,
                                      "critical": r.critical} for r in j.skill_requirements.all()],
                    "qualifications": [q.code for q in j.required_qualifications.all()]})
    return Response(out)


@api_view(["GET"])
def matrix(request):
    entity_id = _entity(request)
    if not has_any(request.user, perms.ASSESS, entity_id) and not is_officer(request.user, entity_id):
        raise PermissionDenied(perms.ASSESS)
    qs = skills_svc.employees_in_scope(request.user, entity_id, perms.ASSESS)
    if request.query_params.get("unit"):
        qs = qs.filter(unit_id=request.query_params["unit"])
    if not is_officer(request.user, entity_id):
        qs = qs.exclude(user_id=request.user.pk)
    return Response(skills_svc.matrix(entity_id, qs.order_by("last_name")))


@api_view(["POST"])
def needs_from_gaps(request):
    entity_id = _entity(request)
    qs = hr.working_employees(entity_id)
    if request.data.get("unit"):
        qs = qs.filter(unit_id=request.data["unit"])
    n = skills_svc.needs_from_gaps(actor=request.user, entity_id=entity_id, employees=qs,
                                   critical_only=_bool(request.data.get("critical_only", True)))
    return Response({"created": n})


@api_view(["GET"])
def employee(request, pk):
    """F05 — one employee: skills, gaps, assessments, qualifications, trainings."""
    e = _owned(Employee, request, pk)
    if not can_see(request.user, e):
        raise PermissionDenied(perms.VIEW)
    return Response({
        "id": str(e.pk), "name": e.full_name, "number": e.number, "job": e.job.name if e.job_id else None,
        "can_assess": not is_self(request.user, e) and (is_officer(request.user, e.entity_id)
                                                        or can_on(request.user, perms.ASSESS, e)),
        "skills": [s.employee_skill(x) for x in e.skills.select_related("skill__family")],
        "gaps": skills_svc.gaps(e),
        "assessments": [s.assessment(a) for a in e.skill_assessments.select_related("skill")[:50]],
        "qualifications": [s.qualification(q) for q in e.qualifications.select_related("qtype")],
        "history": reports.history(e.entity_id, employee=e)["rows"],
        "plans": [s.dev_plan(p) for p in e.development_plans.prefetch_related("actions")],
    })


@api_view(["GET", "POST"])
def assessments(request):
    entity_id = _entity(request)
    if request.method == "POST":
        e = _employee(entity_id, request.data.get("employee_id"))
        skill = _ref(m.Skill, entity_id, request.data.get("skill_id"), "skill_id", required=True)
        a = skills_svc.assess(actor=request.user, employee=e, skill=skill,
                              level=_int(request.data.get("level"), "level", required=True),
                              comment=request.data.get("comment", ""))
        return Response(s.assessment(a), status=status.HTTP_201_CREATED)
    qs = m.SkillAssessment.objects.filter(entity_id=entity_id, status="proposed").select_related("employee", "skill")
    visible = [a for a in qs if not is_self(request.user, a.employee) and
               (is_officer(request.user, entity_id) or can_on(request.user, perms.ASSESS, a.employee))]
    return Response([s.assessment(a) for a in visible])


@api_view(["POST"])
def assessment_decide(request, pk):
    a = _owned(m.SkillAssessment, request, pk)
    a = skills_svc.decide(actor=request.user, assessment=a, approve=_bool(request.data.get("approve")),
                          level=_int(request.data.get("level"), "level"), comment=request.data.get("comment", ""))
    return Response(s.assessment(a))


# ── F06–F07 catalogue ───────────────────────────────────────────────────────────────────────
def _course_data(entity_id: int, d) -> dict:
    out = {}
    for f in ("name", "objectives", "program", "prerequisites", "audience"):
        if f in d:
            out[f] = (d.get(f) or "").strip()
    if "modality" in d:
        if d["modality"] not in m.Course.Modality.values:
            raise ValidationError({"modality": _("Unknown modality.")})
        out["modality"] = d["modality"]
    for f in ("internal", "visible"):
        if f in d:
            out[f] = _bool(d[f])
    if "hours" in d:
        out["hours"] = _dec(d["hours"], "hours")
    if "cost_per_participant" in d:
        out["cost_per_participant"] = _dec(d["cost_per_participant"], "cost_per_participant")
    if "attendance_threshold" in d:
        out["attendance_threshold"] = _int(d["attendance_threshold"], "attendance_threshold")
    if "pass_mark" in d:
        out["pass_mark"] = _dec(d["pass_mark"], "pass_mark") if d["pass_mark"] not in (None, "") else None
    for f, model in (("category", m.CourseCategory), ("provider", m.Provider),
                     ("qualification_type", m.QualificationType), ("reaction_form", m.EvaluationForm)):
        if f"{f}_id" in d:
            out[f] = _ref(model, entity_id, d[f"{f}_id"], f"{f}_id")
    return out


def _course_skills(course: m.Course, items) -> None:
    if items is None:
        return
    course.skill_targets.all().delete()
    for it in items:
        skill = _ref(m.Skill, course.entity_id, it.get("skill_id"), "skills", required=True)
        level = _int(it.get("level"), "skills", required=True)
        skills_svc.check_level(skill, level, "skills")
        m.CourseSkill.objects.create(course=course, skill=skill, level=level)


@api_view(["GET", "POST"])
def courses(request):
    entity_id = _entity(request)
    if request.method == "POST":
        require(request.user, perms.MANAGE, entity_id)
        code = (request.data.get("code") or "").strip().upper()
        if not code or not (request.data.get("name") or "").strip():
            raise ValidationError({"code": _("Code and name are required.")})
        if m.Course.objects.filter(entity_id=entity_id, code=code).exists():
            raise ValidationError({"code": _("This code already exists.")})
        with transaction.atomic():
            c = m.Course(entity_id=entity_id, code=code, created_by=request.user,
                         **_course_data(entity_id, request.data))
            c.full_clean()
            c.save()
            _course_skills(c, request.data.get("skills"))
        return Response(s.course(c), status=status.HTTP_201_CREATED)
    if not (has_any(request.user, perms.VIEW, entity_id) or as_bool("catalog.visible_to_employees", entity_id)):
        raise PermissionDenied(perms.VIEW)
    qs = m.Course.objects.filter(entity_id=entity_id).select_related("category", "provider", "qualification_type")
    if not is_officer(request.user, entity_id):
        qs = qs.filter(is_active=True, visible=True)
    return Response({
        "courses": [s.course(c) for c in qs.prefetch_related("skill_targets__skill")],
        "categories": [{"id": str(c.pk), "code": c.code, "name": c.name, "color": c.color}
                       for c in m.CourseCategory.objects.filter(entity_id=entity_id, is_active=True)],
        "providers": [s.provider(p) for p in m.Provider.objects.filter(entity_id=entity_id)],
        "trainers": [{"id": str(t.pk), "label": t.label, "internal": bool(t.employee_id)}
                     for t in m.Trainer.objects.filter(entity_id=entity_id, is_active=True).select_related("employee")],
        "forms": [{"id": str(f.pk), "code": f.code, "name": f.name, "kind": f.kind}
                  for f in m.EvaluationForm.objects.filter(entity_id=entity_id, is_active=True)],
        "manage": is_officer(request.user, entity_id),
    })


@api_view(["PATCH"])
def course_detail(request, pk):
    c = _owned(m.Course, request, pk)
    require(request.user, perms.MANAGE, c.entity_id)
    with transaction.atomic():
        for k, v in _course_data(c.entity_id, request.data).items():
            setattr(c, k, v)
        if "is_active" in request.data:
            c.is_active = _bool(request.data["is_active"])
        c.full_clean()
        c.save()
        _course_skills(c, request.data.get("skills"))
    return Response(s.course(c))


@api_view(["POST"])
def providers(request):
    entity_id = _entity(request)
    require(request.user, perms.MANAGE, entity_id)
    d = request.data
    code = (d.get("code") or "").strip().upper()
    if not code or not (d.get("name") or "").strip():
        raise ValidationError({"code": _("Code and name are required.")})
    if m.Provider.objects.filter(entity_id=entity_id, code=code).exists():
        raise ValidationError({"code": _("This code already exists.")})
    p = m.Provider.objects.create(entity_id=entity_id, code=code, name=d["name"].strip(), contact=d.get("contact", ""),
                                  accreditation_number=d.get("accreditation_number", ""),
                                  accreditation_until=_date(d.get("accreditation_until"), "accreditation_until",
                                                            required=False), created_by=request.user)
    return Response(s.provider(p), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def trainers(request):
    entity_id = _entity(request)
    require(request.user, perms.MANAGE, entity_id)
    e = _ref(Employee, entity_id, request.data.get("employee_id"), "employee_id")
    name = (request.data.get("name") or "").strip()
    if e is None and not name:
        raise ValidationError({"name": _("Choose an employee or give a name.")})
    t = m.Trainer.objects.create(entity_id=entity_id, employee=e, name=name if e is None else "",
                                 provider=_ref(m.Provider, entity_id, request.data.get("provider_id"), "provider_id"),
                                 created_by=request.user)
    return Response({"id": str(t.pk), "label": t.label}, status=status.HTTP_201_CREATED)


# ── F08–F10 qualifications ──────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def qualification_types(request):
    entity_id = _entity(request)
    if request.method == "POST":
        require(request.user, perms.MANAGE_REFERENCE, entity_id)
        code = (request.data.get("code") or "").strip().upper()
        if not code or not (request.data.get("name") or "").strip():
            raise ValidationError({"code": _("Code and name are required.")})
        if m.QualificationType.objects.filter(entity_id=entity_id, code=code).exists():
            raise ValidationError({"code": _("This code already exists.")})
        t = m.QualificationType.objects.create(entity_id=entity_id, code=code, name=request.data["name"].strip(),
                                               created_by=request.user)
        _qtype_update(t, request.data)
        return Response(s.qtype(t), status=status.HTTP_201_CREATED)
    require_any(request.user, perms.VIEW, entity_id)
    return Response([s.qtype(t) for t in m.QualificationType.objects.filter(entity_id=entity_id).prefetch_related(
        "required_for_jobs")])


def _qtype_update(t: m.QualificationType, d) -> None:
    for f in ("name", "source"):
        if f in d:
            setattr(t, f, d[f] or "")
    for f in ("validity_months", "notice_days"):
        if f in d:
            setattr(t, f, _int(d[f], f))
    for f in ("blocking", "is_active"):
        if f in d:
            setattr(t, f, _bool(d[f]))
    if "recycling_course_id" in d:
        t.recycling_course = _ref(m.Course, t.entity_id, d["recycling_course_id"], "recycling_course_id")
    if _bool(d.get("confirm")):
        t.verify = False
    t.full_clean()
    t.save()
    if "job_ids" in d:
        t.required_for_jobs.set([_ref(Job, t.entity_id, j, "job_ids", required=True) for j in d["job_ids"] or []])


@api_view(["PATCH"])
def qualification_type_detail(request, pk):
    t = _owned(m.QualificationType, request, pk)
    require(request.user, perms.MANAGE_REFERENCE, t.entity_id)
    with transaction.atomic():
        if _bool(request.data.get("confirm")):
            audit.log(actor=request.user, action="training.qualification_type_confirmed", obj=t)
        _qtype_update(t, request.data)
    return Response(s.qtype(t))


@api_view(["GET", "POST"])
def qualifications(request):
    entity_id = _entity(request)
    if request.method == "POST":
        e = _employee(entity_id, request.data.get("employee_id"))
        t = _ref(m.QualificationType, entity_id, request.data.get("qtype_id"), "qtype_id", required=True)
        q = quals.grant(actor=request.user, employee=e, qtype=t,
                        obtained_on=_date(request.data.get("obtained_on"), "obtained_on"),
                        proof=request.data.get("proof", ""))
        return Response(s.qualification(q), status=status.HTTP_201_CREATED)
    qs = m.Qualification.objects.filter(entity_id=entity_id).select_related("employee", "qtype")
    if not is_officer(request.user, entity_id):
        qs = qs.filter(employee__in=skills_svc.employees_in_scope(request.user, entity_id, perms.VIEW))
    days = _int(request.query_params.get("days"), "days")
    if days is not None:
        qs = qs.filter(expires_on__lte=timezone.localdate() + dt.timedelta(days=days)).exclude(status="revoked")
    return Response({"qualifications": [s.qualification(q, with_employee=True) for q in qs[:500]],
                     "missing": skills_svc.qualifications_missing(entity_id, timezone.localdate())
                     if is_officer(request.user, entity_id) else []})


@api_view(["POST"])
def qualification_revoke(request, pk):
    q = _owned(m.Qualification, request, pk)
    return Response(s.qualification(quals.revoke(actor=request.user, qualification=q,
                                                 reason=request.data.get("reason", ""))))


# ── F11–F12 needs and plan ──────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def needs(request):
    entity_id = _entity(request)
    if request.method == "POST":
        e = _employee(entity_id, request.data.get("employee_id"))
        n = needs_svc.request_need(
            actor=request.user, employee=e,
            course=_ref(m.Course, entity_id, request.data.get("course_id"), "course_id"),
            skill=_ref(m.Skill, entity_id, request.data.get("skill_id"), "skill_id"),
            target_level=_int(request.data.get("target_level"), "target_level"),
            reason=request.data.get("reason", ""), origin=request.data.get("origin") or None,
            priority=_int(request.data.get("priority"), "priority") or 2)
        return Response(s.need(n), status=status.HTTP_201_CREATED)
    qs = m.TrainingNeed.objects.filter(entity_id=entity_id).select_related("employee", "course", "skill",
                                                                           "qualification_type")
    if not is_officer(request.user, entity_id):
        qs = qs.filter(employee__in=skills_svc.employees_in_scope(request.user, entity_id, perms.ASSESS))
    st = request.query_params.get("status")
    qs = qs.filter(status=st) if st else qs.filter(status__in=m.TrainingNeed.OPEN)
    return Response([s.need(n, with_employee=True) for n in qs[:500]])


@api_view(["POST"])
def need_decide(request, pk):
    n = _owned(m.TrainingNeed, request, pk)
    return Response(s.need(needs_svc.decide_need(actor=request.user, need=n, approve=_bool(request.data.get("approve")),
                                                 note=request.data.get("note", ""))))


@api_view(["GET", "POST"])
def plans(request):
    entity_id = _entity(request)
    if request.method == "POST":
        p = needs_svc.create_plan(actor=request.user, entity_id=entity_id,
                                  year=_int(request.data.get("year"), "year", required=True),
                                  budget=_dec(request.data.get("budget"), "budget"))
        return Response(s.plan(p), status=status.HTTP_201_CREATED)
    require_any(request.user, perms.VIEW, entity_id)
    return Response([s.plan(p) for p in m.TrainingPlan.objects.filter(entity_id=entity_id)])


@api_view(["GET", "PATCH"])
def plan_detail(request, pk):
    p = _owned(m.TrainingPlan, request, pk)
    if request.method == "PATCH":
        needs_svc.update_plan(actor=request.user, plan=p, budget=_dec(request.data.get("budget"), "budget"))
    require_any(request.user, perms.VIEW, p.entity_id)
    return Response({**s.plan(p), "report": reports.plan(p.entity_id, p.year)["rows"],
                     "lines": [{"id": str(ln.pk), "course": ln.course.name, "course_id": str(ln.course_id),
                                "seats": ln.seats, "budget": ln.budget, "note": ln.note}
                               for ln in p.lines.select_related("course")]})


@api_view(["POST"])
def plan_lines(request, pk):
    p = _owned(m.TrainingPlan, request, pk)
    course = _ref(m.Course, p.entity_id, request.data.get("course_id"), "course_id", required=True)
    need_ids = request.data.get("need_ids") or []
    line = needs_svc.add_line(actor=request.user, plan=p, course=course,
                              seats=_int(request.data.get("seats"), "seats") or 1,
                              budget=_dec(request.data.get("budget"), "budget"), note=request.data.get("note", ""),
                              needs=list(m.TrainingNeed.objects.filter(entity_id=p.entity_id, pk__in=need_ids)))
    return Response({"id": str(line.pk)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def plan_action(request, pk, action):
    p = _owned(m.TrainingPlan, request, pk)
    if action == "copy":
        return Response(s.plan(needs_svc.copy_plan(actor=request.user, plan=p)))
    return Response(s.plan(needs_svc.plan_action(actor=request.user, plan=p, action=action)))


# ── F13–F16 sessions ────────────────────────────────────────────────────────────────────────
@api_view(["GET", "POST"])
def sessions(request):
    entity_id = _entity(request)
    if request.method == "POST":
        d = request.data
        course = _ref(m.Course, entity_id, d.get("course_id"), "course_id", required=True)
        x = sess.create_session(
            actor=request.user, course=course, starts_on=_date(d.get("starts_on"), "starts_on"),
            ends_on=_date(d.get("ends_on") or d.get("starts_on"), "ends_on"), place=d.get("place", ""),
            capacity_min=_int(d.get("capacity_min"), "capacity_min") or 0,
            capacity_max=_int(d.get("capacity_max"), "capacity_max") or 12,
            plan_line=_ref(m.PlanLine, entity_id, d.get("plan_line_id"), "plan_line_id"),
            trainers=list(m.Trainer.objects.filter(entity_id=entity_id, pk__in=d.get("trainer_ids") or [])))
        return Response(s.session(x), status=status.HTTP_201_CREATED)
    officer = is_officer(request.user, entity_id)
    qs = m.Session.objects.filter(entity_id=entity_id, historical=False).select_related("course")
    if not officer:
        qs = qs.filter(trainers__employee__user_id=request.user.pk)
    st = request.query_params.get("status")
    if st:
        qs = qs.filter(status=st)
    year = _int(request.query_params.get("year"), "year")
    if year:
        qs = qs.filter(starts_on__year=year)
    return Response({"sessions": [s.session(x) for x in qs.distinct()[:300]], "manage": officer})


def _visible_session(request, pk) -> m.Session:
    x = _owned(m.Session, request, pk)
    if not (is_officer(request.user, x.entity_id) or x.trainers.filter(employee__user_id=request.user.pk).exists()):
        raise PermissionDenied(perms.MANAGE)
    return x


@api_view(["GET"])
def session_detail(request, pk):
    x = _visible_session(request, pk)
    if request.query_params.get("as") == "pdf":
        return _file(attendance_sheet_pdf(x), "application/pdf", f"emargement-{x.number}.pdf")
    if request.query_params.get("as") == "ics":
        return _file(s.ics(x), "text/calendar; charset=utf-8", f"{x.number}.ics")
    slots = list(x.slots.all())
    marks = {(a.enrollment_id, a.slot_id): a.status for a in m.SlotAttendance.objects.filter(slot__session=x)}
    return Response({
        **s.session(x), "manage": is_officer(request.user, x.entity_id),
        "course": s.course(x.course), "cancel_reason": x.cancel_reason,
        "trainers": [{"id": str(t.pk), "label": t.label} for t in x.trainers.all()],
        "slots": [{"id": str(sl.pk), "date": sl.date, "part": sl.part, "hours": sl.hours} for sl in slots],
        "enrollments": [{**s.enrollment(en),
                         "attendance": {str(sl.pk): marks.get((en.pk, sl.pk), "") for sl in slots}}
                        for en in x.enrollments.select_related("employee", "certificate")],
        "costs": [{"id": str(c.pk), "nature": c.nature, "planned": c.planned, "actual": c.actual, "funder": c.funder,
                   "funded": c.funded} for c in x.costs.all()],
    })


@api_view(["POST"])
def session_enroll(request, pk):
    x = _owned(m.Session, request, pk)
    ids = request.data.get("employee_ids") or [request.data.get("employee_id")]
    need = _ref(m.TrainingNeed, x.entity_id, request.data.get("need_id"), "need_id")
    out, warnings = [], {}
    with transaction.atomic():
        for eid in ids:
            e = _employee(x.entity_id, eid)
            en, w = sess.enroll(actor=request.user, session=x, employee=e, need=need)
            out.append(s.enrollment(en))
            if w:
                warnings[e.full_name] = w
    return Response({"enrollments": out, "warnings": warnings}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def session_attendance(request, pk):
    x = _owned(m.Session, request, pk)
    return Response({"saved": sess.mark_attendance(actor=request.user, session=x, rows=request.data.get("rows") or [])})


@api_view(["POST"])
def session_costs(request, pk):
    x = _owned(m.Session, request, pk)
    d = request.data
    c = sess.add_cost(actor=request.user, session=x, nature=d.get("nature", ""),
                      planned=_dec(d.get("planned"), "planned"),
                      actual=_dec(d.get("actual"), "actual"), funder=d.get("funder", ""),
                      funded=_dec(d.get("funded"), "funded"))
    return Response({"id": str(c.pk)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def session_action(request, pk, action):
    x = _owned(m.Session, request, pk)
    if action == "close":
        return Response(sess.close_session(actor=request.user, session=x))
    return Response(s.session(sess.session_action(actor=request.user, session=x, action=action,
                                                  reason=request.data.get("reason", ""))))


@api_view(["POST"])
def enrollment_action(request, pk, action):
    en = _owned(m.Enrollment, request, pk)
    if action == "withdraw":
        en = sess.withdraw(actor=request.user, enrollment=en, reason=request.data.get("reason", ""))
    elif action == "score":
        en = sess.set_score(actor=request.user, enrollment=en, score=request.data.get("score"))
    else:
        raise NotFound(action)
    return Response(s.enrollment(en))


@api_view(["GET"])
def certificate(request, pk):
    c = _owned(m.Certificate, request, pk)
    if not can_see(request.user, c.enrollment.employee):
        raise PermissionDenied(perms.VIEW)
    return _file(certificate_pdf(c), "application/pdf", f"attestation-{c.number}.pdf")


@api_view(["GET", "POST"])
def evaluation(request, pk):
    ev = _owned(m.Evaluation, request, pk)
    if not evals.may_answer(request.user, ev):
        raise PermissionDenied(perms.VIEW)
    if request.method == "POST":
        ev = evals.submit(actor=request.user, evaluation=ev, answers=request.data.get("answers") or {})
    return Response({**s.evaluation(ev), "questions": [{"code": q.code, "text": q.text, "kind": q.kind}
                                                      for q in ev.form.questions.all()],
                     "answers": ev.answers})


# ── F20 development plans ───────────────────────────────────────────────────────────────────
@api_view(["POST"])
def development(request):
    entity_id = _entity(request)
    e = _employee(entity_id, request.data.get("employee_id"))
    p = dev.create_plan(actor=request.user, employee=e, title=request.data.get("title", ""),
                        starts_on=_date(request.data.get("starts_on"), "starts_on", required=False)
                        or timezone.localdate(),
                        ends_on=_date(request.data.get("ends_on"), "ends_on", required=False))
    return Response(s.dev_plan(p), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def development_actions(request, pk):
    p = _owned(m.DevelopmentPlan, request, pk)
    d = request.data
    a = dev.add_action(actor=request.user, plan=p, kind=d.get("kind", ""), label=d.get("label", ""),
                       skill=_ref(m.Skill, p.entity_id, d.get("skill_id"), "skill_id"),
                       target_level=_int(d.get("target_level"), "target_level"),
                       course=_ref(m.Course, p.entity_id, d.get("course_id"), "course_id"),
                       due_on=_date(d.get("due_on"), "due_on", required=False))
    return Response({"id": str(a.pk)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def development_action(request, pk):
    a = _owned(m.DevelopmentAction, request, pk)
    dev.set_action_status(actor=request.user, action=a, status=request.data.get("status", ""))
    return Response({"ok": True})


# ── F22 reports, F24 history ────────────────────────────────────────────────────────────────
@api_view(["GET"])
def report(request, name):
    entity_id = _entity(request)
    require(request.user, perms.REPORT, entity_id)
    fn = reports.REPORTS.get(name)
    if fn is None:
        raise NotFound(name)
    today = timezone.localdate()
    year = _int(request.query_params.get("year"), "year") or today.year
    start = _date(request.query_params.get("start"), "start", required=False) or dt.date(year, 1, 1)
    end = _date(request.query_params.get("end"), "end", required=False) or dt.date(year, 12, 31)
    data = fn(entity_id, year=year, start=start, end=end, days=_int(request.query_params.get("days"), "days") or 90)
    if request.query_params.get("as") == "csv":
        return _csv(data, f"formation-{name}.csv")
    return Response(data)


@api_view(["POST"])
def history_import(request):
    entity_id = _entity(request)
    f = request.FILES.get("file")
    if f is None:
        raise ValidationError({"file": _("Choose a file.")})
    return Response(hist.import_history(actor=request.user, entity_id=entity_id, content=f.read(),
                                        dry_run=_bool(request.data.get("dry_run", True))))


# ── Configuration ───────────────────────────────────────────────────────────────────────────
@api_view(["GET", "PATCH"])
def config(request):
    entity_id = _entity(request)
    if request.method == "PATCH":
        key = request.data.get("key")
        if key not in specs("training"):
            raise ValidationError({"key": _("Unknown parameter.")})
        set_setting("training", key, request.data.get("value"), actor=request.user, target_id=entity_id)
    require_any(request.user, perms.VIEW, entity_id)
    entity = Entity.objects.get(pk=entity_id)
    today = timezone.localdate()
    return Response({
        "checks": [{"code": c.code, "label": str(c.label), "ok": c.ok, "blocking": c.blocking,
                    "message": str(c.message), "fix": c.fix} for c in configuration.status("training", entity_id)],
        "settings": [{"key": k, "code": sp.code, "label": sp.label, "type": sp.type, "section": sp.section,
                      "value": resolve("training", k, entity=entity_id).value} for k, sp in specs("training").items()],
        "next_session": sequences.preview(name="training.session", entity=entity, on=today,
                                          pattern=setting("numbering.session_pattern", entity_id)),
        "next_certificate": sequences.preview(name="training.certificate", entity=entity, on=today,
                                              pattern=setting("numbering.certificate_pattern", entity_id)),
        "admin": can(request.user, perms.ADMIN, entity_id),
        "reference": can(request.user, perms.MANAGE_REFERENCE, entity_id),
    })


@api_view(["POST"])
def install_defaults(request):
    entity_id = _entity(request)
    require(request.user, perms.ADMIN, entity_id)
    return Response(defaults.install(entity_id))
