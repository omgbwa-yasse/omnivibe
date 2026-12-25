"""Module 42 École: school years, levels, classes, subjects, students, enrolments, terms, assessments,
grades, report cards and tuition fees (billed through 17 Ventes)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class SchoolYear(SectorModel):
    name = models.CharField(_("name"), max_length=20, help_text="2026-2027")
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"))
    is_current = models.BooleanField(_("current"), default=False)


class Level(SectorModel):
    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=80)
    order = models.PositiveIntegerField(_("order"), default=0)
    next_level = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")


class Subject(SectorModel):
    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=80)


class SchoolClass(SectorModel):
    year = models.ForeignKey(SchoolYear, on_delete=models.PROTECT, related_name="classes")
    level = models.ForeignKey(Level, on_delete=models.PROTECT, related_name="classes")
    name = models.CharField(_("name"), max_length=40)
    capacity = models.PositiveIntegerField(_("capacity"), default=40)
    main_teacher = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")


class ClassSubject(SectorModel):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="subjects")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="+")
    coefficient = models.DecimalField(_("coefficient"), max_digits=4, decimal_places=1, default=1)
    teacher = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")


class Student(SectorModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    guardian = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+", help_text=_("Parent or guardian billed for fees"))
    registration_number = models.CharField(_("registration number"), max_length=40, blank=True)
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    gender = models.CharField(_("gender"), max_length=1, blank=True, choices=[("F", "F"), ("M", "M")])


class Enrollment(SectorModel):
    class State(models.TextChoices):
        ACTIVE = "active", _("Enrolled")
        TRANSFERRED = "transferred", _("Transferred")
        WITHDRAWN = "withdrawn", _("Withdrawn")
        COMPLETED = "completed", _("Completed")

    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="enrollments")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="enrollments")
    date = models.DateField(_("date"))
    state = models.CharField(_("state"), max_length=12, choices=State.choices, default=State.ACTIVE)
    decision = models.CharField(_("end-of-year decision"), max_length=12, blank=True,
                                choices=[("promoted", _("Promoted")), ("repeat", _("Repeats")),
                                         ("excluded", _("Excluded"))])


class Term(SectorModel):
    year = models.ForeignKey(SchoolYear, on_delete=models.CASCADE, related_name="terms")
    name = models.CharField(_("name"), max_length=40)
    order = models.PositiveIntegerField(_("order"), default=1)
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"))
    closed = models.BooleanField(_("closed"), default=False)


class Assessment(SectorModel):
    class_subject = models.ForeignKey(ClassSubject, on_delete=models.CASCADE, related_name="assessments")
    term = models.ForeignKey(Term, on_delete=models.PROTECT, related_name="assessments")
    name = models.CharField(_("name"), max_length=80)
    date = models.DateField(_("date"))
    max_score = models.DecimalField(_("max score"), max_digits=5, decimal_places=2, default=20)
    weight = models.DecimalField(_("weight"), max_digits=4, decimal_places=2, default=1)


class Grade(SectorModel):
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="grades")
    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="grades")
    score = models.DecimalField(_("score"), max_digits=5, decimal_places=2, null=True, blank=True)
    absent = models.BooleanField(_("absent"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["assessment", "enrollment"], name="school_grade_uniq")]


class ReportCard(SectorModel):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="report_cards")
    term = models.ForeignKey(Term, on_delete=models.PROTECT, related_name="report_cards")
    average = models.DecimalField(_("average"), max_digits=5, decimal_places=2, null=True)
    rank = models.PositiveIntegerField(_("rank"), null=True)
    class_size = models.PositiveIntegerField(_("class size"), default=0)
    details = models.JSONField(_("averages per subject"), default=dict)
    appreciation = models.CharField(_("appreciation"), max_length=255, blank=True)
    published = models.BooleanField(_("published"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "term"], name="school_card_uniq")]


class FeeItem(SectorModel):
    year = models.ForeignKey(SchoolYear, on_delete=models.PROTECT, related_name="fees")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="fees",
                              help_text=_("Empty = every level"))
    label = models.CharField(_("label"), max_length=120)
    amount = money(_("amount"))
    due_date = models.DateField(_("due date"))


class FeeInvoice(SectorModel):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name="fee_invoices")
    fee = models.ForeignKey(FeeItem, on_delete=models.PROTECT, related_name="+")
    invoice = models.ForeignKey("omni_sales.SalesDocument", on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "fee"], name="school_fee_once")]


class AttendanceEntry(SectorModel):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField(_("date"))
    status = models.CharField(_("status"), max_length=10, default="absent",
                              choices=[("absent", _("Absent")), ("late", _("Late")), ("excused", _("Excused"))])
    hours = models.DecimalField(_("hours"), max_digits=4, decimal_places=1, default=1)
