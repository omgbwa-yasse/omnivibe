"""Module 106 Université (LMD).

RG01 one administrative registration per student, program and year; RG02 pedagogical registration only to
the program's UEs, credits per semester ≤ P01; RG03 a UE final score = continuous × w + exam × (1 − w);
the resit mark replaces the first-session exam mark when better; RG04 a UE is validated when the final
score ≥ P02; RG05 compensation (P03): failed UEs of a semester are compensated when the semester average
(weighted by coefficients) ≥ P02 and no UE is under 7/20 (eliminatory mark); RG06 credits are capitalised;
RG07 the diploma is awarded when earned credits ≥ program credits; honours from the overall average
(≥16 Très bien, ≥14 Bien, ≥12 Assez bien, else Passable).
"""
from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, assign_number, emit

from .models import AcademicRegistration, Diploma, ExamMark, ExamSession, Program, TeachingUnit, UnitRegistration

ELIMINATORY = Decimal("7")
TWO = Decimal("0.01")


@transaction.atomic
def register(*, student, program: Program, academic_year: str, level: int = 1, actor=None) -> AcademicRegistration:
    if AcademicRegistration.objects.filter(student=student, program=program, academic_year=academic_year).exists():
        raise RuleError("RG01", "Inscription administrative déjà faite pour cette année.")
    return AcademicRegistration.objects.create(entity=program.entity, student=student, program=program,
                                               academic_year=academic_year, level=level, created_by=actor)


def earned_credits(student, program: Program) -> int:
    return sum(u.credits_earned for u in UnitRegistration.objects.filter(
        registration__student=student, registration__program=program))


@transaction.atomic
def register_units(reg: AcademicRegistration, *, unit_ids: list, actor=None) -> list:
    units = list(TeachingUnit.objects.filter(pk__in=unit_ids))
    if len(units) != len(set(unit_ids)) or any(u.program_id != reg.program_id for u in units):
        raise RuleError("RG02", "UE inconnue ou hors du parcours.", "unit_ids")
    cap = int(get_setting("university", "lmd.max_credits_per_semester", entity=reg.entity))
    by_sem: dict[int, int] = {}
    for u in list(units) + [ur.unit for ur in reg.units.select_related("unit")]:
        by_sem[u.semester] = by_sem.get(u.semester, 0) + u.credits
    over = {s: c for s, c in by_sem.items() if c > cap}
    if over:
        raise RuleError("RG02", f"Plafond de {cap} crédits dépassé : {over}.", "unit_ids")
    acquired = set(UnitRegistration.objects.filter(registration__student=reg.student, credits_earned__gt=0)
                   .values_list("unit_id", flat=True))
    out = [UnitRegistration.objects.get_or_create(registration=reg, unit=u, defaults={"entity": reg.entity})[0]
           for u in units if u.pk not in acquired]
    emit("university.units_registered", reg, count=len(out))
    return out


@transaction.atomic
def record_marks(session: ExamSession, *, marks: dict, continuous: dict | None = None, actor=None) -> int:
    """`marks` = {unit_registration_id: score | None (absent)}; `continuous` the same for CC marks."""
    if session.deliberated:
        raise RuleError("RG03", "Session déjà délibérée.")
    for urid, score in (continuous or {}).items():
        UnitRegistration.objects.filter(pk=urid, entity=session.entity).update(continuous_score=D(score))
    for urid, score in marks.items():
        ur = UnitRegistration.objects.get(pk=urid, entity=session.entity)
        if score is not None and not (ZERO <= D(score) <= 20):
            raise RuleError("RG03", "Note hors barème (0 à 20).", "marks")
        ExamMark.objects.update_or_create(session=session, unit_registration=ur, defaults={
            "entity": session.entity, "score": None if score is None else D(score), "absent": score is None})
    return len(marks)


def unit_final(ur: UnitRegistration) -> Decimal | None:
    exams = [m.score if not m.absent else ZERO for m in ur.marks.all()]
    if not exams:
        return None
    exam = max(exams)                                       # RG03 best of normal / resit
    w = ur.unit.continuous_weight / 100
    cc = ur.continuous_score if ur.continuous_score is not None else exam
    return (cc * w + exam * (1 - w)).quantize(TWO)


@transaction.atomic
def deliberate(session: ExamSession, *, actor=None) -> dict:
    pass_mark = D(get_setting("university", "lmd.pass_mark", entity=session.entity))
    compensation = get_setting("university", "lmd.compensation", entity=session.entity)
    regs = AcademicRegistration.objects.filter(program=session.program, academic_year=session.academic_year)
    stats = {"validated": 0, "compensated": 0, "failed": 0}
    for reg in regs:
        urs = [ur for ur in reg.units.select_related("unit") if ur.unit.semester == session.semester]
        for ur in urs:
            ur.final_score = unit_final(ur)
            ok = ur.final_score is not None and ur.final_score >= pass_mark
            ur.result = "validated" if ok else ("failed" if ur.final_score is not None else "pending")
        scored = [ur for ur in urs if ur.final_score is not None]
        coef = sum((ur.unit.coefficient for ur in scored), ZERO)
        avg = sum((ur.final_score * ur.unit.coefficient for ur in scored), ZERO) / coef if coef else ZERO
        can_compensate = compensation and scored and len(scored) == len(urs) and avg >= pass_mark and \
            all(ur.final_score >= ELIMINATORY for ur in scored)
        for ur in urs:
            if ur.result == "failed" and can_compensate:
                ur.result = "compensated"
            ur.credits_earned = ur.unit.credits if ur.result in ("validated", "compensated") else 0
            ur.save()
            if ur.result in stats:
                stats[ur.result] += 1
            if ur.credits_earned:
                emit("university.unit_validated", ur, result=ur.result)
    session.deliberated = True
    session.save(update_fields=["deliberated", "updated_at"])
    return stats


def overall_average(student, program: Program) -> Decimal | None:
    urs = UnitRegistration.objects.filter(registration__student=student, registration__program=program,
                                          credits_earned__gt=0).select_related("unit")
    w = sum((D(u.unit.credits) for u in urs), ZERO)
    return (sum((u.final_score * u.unit.credits for u in urs), ZERO) / w).quantize(TWO) if w else None


@transaction.atomic
def award_diploma(reg: AcademicRegistration, *, actor=None) -> Diploma:
    credits = earned_credits(reg.student, reg.program)
    if credits < reg.program.credits_required:
        raise RuleError("RG07", f"{credits} crédits acquis sur {reg.program.credits_required}.")
    if Diploma.objects.filter(student=reg.student, program=reg.program).exists():
        raise RuleError("RG07", "Diplôme déjà délivré.")
    avg = overall_average(reg.student, reg.program)
    mention = ("Très bien" if avg >= 16 else "Bien" if avg >= 14 else "Assez bien" if avg >= 12
               else "Passable") if avg is not None else ""
    d = Diploma(entity=reg.entity, student=reg.student, program=reg.program, awarded_on=timezone.localdate(),
                credits=credits, average=avg, mention=mention, created_by=actor)
    assign_number(d, name="university.diploma",
                  pattern=get_setting("university", "numbering.diploma_pattern", entity=reg.entity))
    d.save()
    reg.state = "graduated"
    reg.save(update_fields=["state", "updated_at"])
    emit("university.diploma_awarded", d)
    return d


def transcript(reg: AcademicRegistration) -> list[dict]:
    return [{"unit": ur.unit.code, "name": ur.unit.name, "semester": ur.unit.semester, "credits": ur.unit.credits,
             "final": str(ur.final_score) if ur.final_score is not None else None, "result": ur.result}
            for ur in reg.units.select_related("unit").order_by("unit__semester", "unit__code")]
