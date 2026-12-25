"""Module 42 École.

RG01 one active enrolment per student and school year; RG02 a class never exceeds its capacity;
RG03 a score lies between 0 and the assessment's max score, no grading in a closed term;
RG04 subject average = Σ(score/max × scale × weight)/Σweight over non-absent grades; general average =
Σ(subject avg × coefficient)/Σcoefficient; rank by general average (ties share the rank);
RG05 each fee item is billed once per enrolment to the guardian (else the student), via 17 Ventes;
RG06 end-of-year decision: average ≥ pass mark (P03) → promoted to the level's next level, else repeat.
"""
from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from modules.sales import services as sales
from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, assign_number, emit

from .models import (
    Assessment,
    ClassSubject,
    Enrollment,
    FeeInvoice,
    FeeItem,
    Grade,
    ReportCard,
    SchoolClass,
    Student,
    Term,
)

E = Enrollment.State
TWO = Decimal("0.01")


@transaction.atomic
def register_student(*, entity, contact, guardian=None, birth_date=None, gender: str = "", actor=None) -> Student:
    st = Student(entity=entity, contact=contact, guardian=guardian, birth_date=birth_date, gender=gender,
                 created_by=actor)
    assign_number(st, name="school.student", field="registration_number",
                  pattern=get_setting("school", "numbering.student_pattern", entity=entity))
    st.save()
    return st


@transaction.atomic
def enroll(*, student: Student, school_class: SchoolClass, actor=None) -> Enrollment:
    cls = SchoolClass.objects.select_for_update().get(pk=school_class.pk)
    if Enrollment.objects.filter(student=student, school_class__year=cls.year, state=E.ACTIVE).exists():
        raise RuleError("RG01", "L'élève est déjà inscrit cette année.")
    if cls.enrollments.filter(state=E.ACTIVE).count() >= cls.capacity:
        raise RuleError("RG02", f"La classe {cls.name} est complète ({cls.capacity}).")
    e = Enrollment.objects.create(entity=cls.entity, student=student, school_class=cls,
                                  date=timezone.localdate(), created_by=actor)
    emit("school.enrolled", e, class_id=cls.pk)
    return e


@transaction.atomic
def transfer(e: Enrollment, *, to_class: SchoolClass, actor=None) -> Enrollment:
    if to_class.year_id != e.school_class.year_id:
        raise RuleError("RG01", "Le transfert se fait dans la même année scolaire.")
    e.state = E.TRANSFERRED
    e.save(update_fields=["state", "updated_at"])
    return enroll(student=e.student, school_class=to_class, actor=actor)


@transaction.atomic
def record_grades(assessment: Assessment, *, scores: dict, actor=None) -> int:
    """`scores` = {enrollment_id: score | None (absent)}."""
    if assessment.term.closed:
        raise RuleError("RG03", "Le trimestre est clôturé.")
    n = 0
    for eid, score in scores.items():
        e = Enrollment.objects.get(pk=eid, school_class=assessment.class_subject.school_class_id)
        if score is not None and not (ZERO <= D(score) <= assessment.max_score):
            raise RuleError("RG03", f"Note hors barème (0 à {assessment.max_score}).", "scores")
        Grade.objects.update_or_create(assessment=assessment, enrollment=e, defaults={
            "entity": assessment.entity, "score": None if score is None else D(score), "absent": score is None})
        n += 1
    return n


def subject_average(e: Enrollment, cs: ClassSubject, term: Term, scale: Decimal) -> Decimal | None:
    num = den = ZERO
    for g in Grade.objects.filter(enrollment=e, assessment__class_subject=cs, assessment__term=term,
                                  absent=False).select_related("assessment"):
        num += g.score / g.assessment.max_score * scale * g.assessment.weight
        den += g.assessment.weight
    return (num / den).quantize(TWO) if den else None


@transaction.atomic
def compute_report_cards(school_class: SchoolClass, *, term: Term, publish: bool = False, actor=None) -> list:
    scale = D(get_setting("school", "grading.scale", entity=school_class.entity))
    subjects = list(school_class.subjects.select_related("subject"))
    cards = []
    enrollments = list(school_class.enrollments.filter(state=E.ACTIVE))
    for e in enrollments:
        details, num, den = {}, ZERO, ZERO
        for cs in subjects:
            avg = subject_average(e, cs, term, scale)
            details[cs.subject.code] = None if avg is None else str(avg)
            if avg is not None:
                num += avg * cs.coefficient
                den += cs.coefficient
        card, _ = ReportCard.objects.update_or_create(enrollment=e, term=term, defaults={
            "entity": e.entity, "details": details, "class_size": len(enrollments),
            "average": (num / den).quantize(TWO) if den else None, "published": publish})
        cards.append(card)
    ranked = sorted([c for c in cards if c.average is not None], key=lambda c: -c.average)
    for i, c in enumerate(ranked):
        c.rank = i + 1 if i == 0 or c.average != ranked[i - 1].average else ranked[i - 1].rank
        c.save(update_fields=["rank"])
    if publish:
        emit("school.report_cards_published", school_class, term_id=term.pk)
    return cards


def annual_average(e: Enrollment) -> Decimal | None:
    avgs = [c.average for c in e.report_cards.all() if c.average is not None]
    return (sum(avgs, ZERO) / len(avgs)).quantize(TWO) if avgs else None


@transaction.atomic
def decide_year_end(school_class: SchoolClass, *, actor=None) -> dict:
    pass_mark = D(get_setting("school", "grading.pass_mark", entity=school_class.entity))
    out = {"promoted": 0, "repeat": 0}
    for e in school_class.enrollments.filter(state=E.ACTIVE):
        avg = annual_average(e)
        e.decision = "promoted" if avg is not None and avg >= pass_mark else "repeat"
        e.state = E.COMPLETED
        e.save(update_fields=["decision", "state", "updated_at"])
        out[e.decision] += 1
    return out


@transaction.atomic
def bill_fees(e: Enrollment, *, actor=None) -> list:
    cls = e.school_class
    fees = FeeItem.objects.filter(year=cls.year).filter(Q(level=cls.level) | Q(level__isnull=True))
    created = []
    for fee in fees:
        if FeeInvoice.objects.filter(enrollment=e, fee=fee).exists():
            continue        # RG05
        inv = sales.create_invoice(entity=e.entity, customer=e.student.guardian or e.student.contact,
                                   origin=f"school:{e.pk}", actor=actor,
                                   lines=[{"label": f"{fee.label} — {e.student.contact.name}",
                                           "unit_price": fee.amount}])
        inv.due_date = fee.due_date
        inv.save(update_fields=["due_date"])
        created.append(FeeInvoice.objects.create(entity=e.entity, enrollment=e, fee=fee, invoice=inv))
    if created:
        emit("school.fees_billed", e, count=len(created))
    return created


def fees_balance(e: Enrollment) -> Decimal:
    return sum((fi.invoice.balance for fi in e.fee_invoices.select_related("invoice")), ZERO)
