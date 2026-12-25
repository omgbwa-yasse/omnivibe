"""F01–F05 — skills, job profiles, gaps, polyvalence matrix and employee assessments (RG02–RG06)."""
from __future__ import annotations

import csv
import datetime as dt
import io

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee, Job
from omni.core.permissions import PermissionDenied

from .. import permissions as perms
from ..models import (
    EmployeeSkill,
    JobSkillRequirement,
    QualificationType,
    Skill,
    SkillAssessment,
    SkillFamily,
    TrainingNeed,
)
from ..settings import as_bool
from .common import can_on, is_officer, is_self, managers, notify, require

A = SkillAssessment


def ranks(skill: Skill) -> list[int]:
    return list(skill.family.scale.levels.values_list("rank", flat=True))


def check_level(skill: Skill, level: int, field: str = "level") -> None:
    if level not in ranks(skill):
        raise ValidationError({field: _("This level does not exist in the scale of the skill.")})


# ── F03 profiles ────────────────────────────────────────────────────────────────────────────
def set_requirement(*, actor, job: Job, skill: Skill, level: int | None, critical: bool = False):
    """Add, change or remove (level None) a required skill of a job."""
    require(actor, perms.MANAGE, job.entity_id)
    if skill.entity_id != job.entity_id:
        raise ValidationError({"skill": _("Unknown skill.")})
    if level is None:
        JobSkillRequirement.objects.filter(job=job, skill=skill).delete()
        return None
    check_level(skill, level)
    req, _c = JobSkillRequirement.objects.update_or_create(
        job=job, skill=skill, defaults={"entity_id": job.entity_id, "level": level, "critical": critical})
    return req


# ── F05 assessments ─────────────────────────────────────────────────────────────────────────
def _apply(a: SkillAssessment) -> None:
    """RG03 — the current level is the last validated assessment."""
    current = EmployeeSkill.objects.filter(employee=a.employee, skill=a.skill).first()
    if current and current.assessed_on > a.assessed_on:
        return
    EmployeeSkill.objects.update_or_create(
        employee=a.employee, skill=a.skill,
        defaults={"entity_id": a.entity_id, "level": a.level, "assessed_on": a.assessed_on, "assessment": a})


@transaction.atomic
def assess(*, actor, employee: Employee, skill: Skill, level: int, comment: str = "",
           on: dt.date | None = None) -> SkillAssessment:
    """Manager (or officer) assessment = validated; self-assessment = proposed."""
    if skill.entity_id != employee.entity_id:
        raise ValidationError({"skill": _("Unknown skill.")})
    check_level(skill, level)
    if is_self(actor, employee) and not is_officer(actor, employee.entity_id):
        source, status = A.Source.SELF, A.Status.PROPOSED
    else:
        if not (is_officer(actor, employee.entity_id) or can_on(actor, perms.ASSESS, employee)):
            raise PermissionDenied(perms.ASSESS)
        source, status = A.Source.MANAGER, A.Status.VALIDATED
    a = A.objects.create(entity_id=employee.entity_id, employee=employee, skill=skill, level=level, source=source,
                         status=status, assessed_on=on or timezone.localdate(), comment=comment,
                         created_by=actor, decided_by=actor if status == A.Status.VALIDATED else None,
                         decided_at=timezone.now() if status == A.Status.VALIDATED else None)
    if status == A.Status.VALIDATED:
        _apply(a)
    else:
        notify("N01", entity_id=employee.entity_id, recipients=managers(employee), actor=actor,
               title=_("Skill assessment to validate: %(n)s") % {"n": employee.full_name}, link="/training/skills")
    return a


def propose_from_training(enrollment, skill: Skill, level: int, on: dt.date) -> SkillAssessment:
    """RG04 — proposal for the manager, applied at once when P04 is on."""
    e = enrollment.employee
    auto = as_bool("skills.auto_update", e.entity_id)
    a = A.objects.create(entity_id=e.entity_id, employee=e, skill=skill, level=level, source=A.Source.TRAINING,
                         status=A.Status.VALIDATED if auto else A.Status.PROPOSED, assessed_on=on,
                         session=enrollment.session, decided_at=timezone.now() if auto else None)
    if auto:
        _apply(a)
    return a


@transaction.atomic
def decide(*, actor, assessment: SkillAssessment, approve: bool, level: int | None = None,
           comment: str = "") -> SkillAssessment:
    e = assessment.employee
    if assessment.status != A.Status.PROPOSED:
        raise ValidationError({"status": _("This assessment is already decided.")})
    if is_self(actor, e) or not (is_officer(actor, e.entity_id) or can_on(actor, perms.ASSESS, e)):
        raise PermissionDenied(perms.ASSESS)
    if level is not None:
        check_level(assessment.skill, level)
        assessment.level = level
    assessment.status = A.Status.VALIDATED if approve else A.Status.REJECTED
    assessment.decided_by, assessment.decided_at = actor, timezone.now()
    if comment:
        assessment.comment = (assessment.comment + "\n" + comment).strip()
    assessment.save(update_fields=["level", "status", "decided_by", "decided_at", "comment", "updated_at"])
    if approve:
        _apply(assessment)
    return assessment


# ── F04 gaps and matrix ─────────────────────────────────────────────────────────────────────
def gaps(employee: Employee, on: dt.date | None = None) -> dict:
    """RG05 — gap = max(0, required − held) for the employee's job, plus missing required qualifications."""
    on = on or timezone.localdate()
    held = dict(EmployeeSkill.objects.filter(employee=employee).values_list("skill_id", "level"))
    rows = []
    if employee.job_id:
        for r in JobSkillRequirement.objects.filter(job_id=employee.job_id).select_related("skill"):
            have = held.get(r.skill_id, 0)
            rows.append({"skill_id": str(r.skill_id), "skill": r.skill.name, "code": r.skill.code,
                         "required": r.level, "held": have, "gap": max(0, r.level - have), "critical": r.critical})
    missing = []
    if employee.job_id:
        from .qualifications import valid_on
        for t in QualificationType.objects.filter(required_for_jobs__id=employee.job_id, is_active=True):
            if not valid_on(employee.pk, t.code, on).exists():
                missing.append({"code": t.code, "name": t.name, "blocking": t.blocking})
    return {"job": employee.job.name if employee.job_id else None, "skills": rows, "missing_qualifications": missing}


def matrix(entity_id: int, employees) -> dict:
    """F04 — polyvalence: employees × skills required by their jobs (or held)."""
    employees = list(employees)
    ids = [e.pk for e in employees]
    held = {(s.employee_id, s.skill_id): s.level for s in EmployeeSkill.objects.filter(employee_id__in=ids)}
    req = {}
    for r in JobSkillRequirement.objects.filter(job_id__in={e.job_id for e in employees if e.job_id}):
        req[(r.job_id, r.skill_id)] = (r.level, r.critical)
    skill_ids = {k[1] for k in held} | {k[1] for k in req}
    skills = list(Skill.objects.filter(pk__in=skill_ids).order_by("family__order", "name"))
    rows = []
    for e in employees:
        cells = {}
        for s in skills:
            r = req.get((e.job_id, s.pk))
            level = held.get((e.pk, s.pk), 0)
            cells[str(s.pk)] = {"level": level, "required": r[0] if r else None, "critical": bool(r and r[1]),
                                "gap": max(0, r[0] - level) if r else 0}
        rows.append({"employee_id": str(e.pk), "name": e.full_name, "job": e.job.name if e.job_id else "",
                     "cells": cells})
    return {"skills": [{"id": str(s.pk), "code": s.code, "name": s.name} for s in skills], "rows": rows}


@transaction.atomic
def needs_from_gaps(*, actor, entity_id: int, employees, critical_only: bool = True) -> int:
    """F04 — create approved needs for the gaps (RG06: never twice the same open need)."""
    require(actor, perms.MANAGE, entity_id)
    n = 0
    for e in employees:
        for g in gaps(e)["skills"]:
            if g["gap"] <= 0 or (critical_only and not g["critical"]):
                continue
            if TrainingNeed.objects.filter(employee=e, skill_id=g["skill_id"], status__in=TrainingNeed.OPEN).exists():
                continue
            TrainingNeed.objects.create(entity_id=entity_id, employee=e, skill_id=g["skill_id"],
                                        target_level=g["required"], origin=TrainingNeed.Origin.GAP,
                                        status=TrainingNeed.Status.APPROVED, priority=1 if g["critical"] else 2,
                                        decided_by=actor, decided_at=timezone.now(), created_by=actor)
            n += 1
    return n


# ── F02 import ──────────────────────────────────────────────────────────────────────────────
def import_skills(*, actor, entity_id: int, content: bytes, dry_run: bool = True) -> dict:
    """CSV `code;libelle;famille;description;uri`: all or nothing, existing codes completed, never overwritten."""
    require(actor, perms.MANAGE_REFERENCE, entity_id)
    text = content.decode("utf-8-sig")
    families = {f.code: f for f in SkillFamily.objects.filter(entity_id=entity_id)}
    rows, errors = [], []
    for i, row in enumerate(csv.reader(io.StringIO(text), delimiter=";"), start=1):
        if not row or (i == 1 and row[0].strip().lower() == "code"):
            continue
        row = [c.strip() for c in row] + [""] * 5
        code, name, fam = row[0].upper(), row[1], row[2].upper()
        if not code or not name:
            errors.append({"line": i, "error": _("Code and label are required.")})
        elif fam not in families:
            errors.append({"line": i, "error": _("Unknown family %(f)s.") % {"f": fam}})
        else:
            rows.append((code, name, families[fam], row[3], row[4]))
    result = {"valid": len(rows), "errors": errors, "created": 0}
    if dry_run or errors:
        return result
    with transaction.atomic():
        for code, name, fam, desc, uri in rows:
            s, created = Skill.objects.get_or_create(entity_id=entity_id, code=code, defaults={
                "name": name, "family": fam, "description": desc, "external_uri": uri, "created_by": actor})
            if not created:
                changed = [f for f, v in (("description", desc), ("external_uri", uri)) if v and not getattr(s, f)]
                for f in changed:
                    setattr(s, f, desc if f == "description" else uri)
                if changed:
                    s.save(update_fields=changed)
            result["created"] += created
    return result


def employees_in_scope(actor, entity_id: int, permission: str = perms.VIEW):
    """Working employees visible to the actor (officer: all; manager: HR scope; employee: self)."""
    qs = hr.working_employees(entity_id).select_related("job", "unit")
    if is_officer(actor, entity_id):
        return qs
    return qs.filter(pk__in=hr.employees_with(actor, permission).values("pk"))


def qualifications_missing(entity_id: int, on: dt.date) -> list[dict]:
    """R05 — titulars of a job without a valid required qualification."""
    from .qualifications import valid_on
    out = []
    for t in QualificationType.objects.filter(entity_id=entity_id, is_active=True).prefetch_related(
            "required_for_jobs"):
        jobs = [j.pk for j in t.required_for_jobs.all()]
        if not jobs:
            continue
        for e in hr.working_employees(entity_id, on).filter(job_id__in=jobs):
            if not valid_on(e.pk, t.code, on).exists():
                out.append({"employee": e.full_name, "number": e.number, "qualification": t.name,
                            "blocking": t.blocking})
    return out

