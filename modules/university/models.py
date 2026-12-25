"""Module 106 Université (LMD): faculties, programs (licence, master, doctorat), semesters, teaching units
(UE) with ECTS credits, pedagogical registrations, exam sessions (normal, resit), results, diplomas.
Students are the 42 École `Student` records."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Faculty(SectorModel):
    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=150)


class Program(SectorModel):
    class Degree(models.TextChoices):
        LICENCE = "L", _("Licence (bachelor)")
        MASTER = "M", _("Master")
        DOCTORAT = "D", _("Doctorate")

    faculty = models.ForeignKey(Faculty, on_delete=models.PROTECT, related_name="programs")
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=200)
    degree = models.CharField(_("degree"), max_length=1, choices=Degree.choices)
    semesters = models.PositiveIntegerField(_("number of semesters"), default=6)
    credits_required = models.PositiveIntegerField(_("credits required"), default=180)


class TeachingUnit(SectorModel):
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="units")
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=200)
    semester = models.PositiveIntegerField(_("semester"))
    credits = models.PositiveIntegerField(_("ECTS credits"))
    coefficient = models.DecimalField(_("coefficient"), max_digits=4, decimal_places=1, default=1)
    mandatory = models.BooleanField(_("mandatory"), default=True)
    continuous_weight = models.DecimalField(_("continuous assessment weight %"), max_digits=5, decimal_places=2,
                                            default=40)


class AcademicRegistration(SectorModel):
    """Administrative registration of a student in a program for an academic year."""
    student = models.ForeignKey("omni_school.Student", on_delete=models.PROTECT, related_name="+")
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="registrations")
    academic_year = models.CharField(_("academic year"), max_length=9)
    level = models.PositiveIntegerField(_("year of study"), default=1)
    state = models.CharField(_("state"), max_length=10, default="active",
                             choices=[("active", _("Active")), ("suspended", _("Suspended")),
                                      ("graduated", _("Graduated")), ("withdrawn", _("Withdrawn"))])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["student", "program", "academic_year"],
                                               name="univ_reg_uniq")]


class UnitRegistration(SectorModel):
    """Pedagogical registration: the student takes this UE this year."""
    registration = models.ForeignKey(AcademicRegistration, on_delete=models.CASCADE, related_name="units")
    unit = models.ForeignKey(TeachingUnit, on_delete=models.PROTECT, related_name="+")
    continuous_score = models.DecimalField(_("continuous assessment /20"), max_digits=4, decimal_places=2,
                                           null=True, blank=True)
    final_score = models.DecimalField(_("final /20"), max_digits=4, decimal_places=2, null=True, blank=True)
    result = models.CharField(_("result"), max_length=12, default="pending",
                              choices=[("pending", _("Pending")), ("validated", _("Validated")),
                                       ("compensated", _("Compensated")), ("failed", _("Failed"))])
    credits_earned = models.PositiveIntegerField(_("credits earned"), default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["registration", "unit"], name="univ_unit_reg_uniq")]


class ExamSession(SectorModel):
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="exam_sessions")
    academic_year = models.CharField(_("academic year"), max_length=9)
    semester = models.PositiveIntegerField(_("semester"))
    kind = models.CharField(_("kind"), max_length=8, default="normal",
                            choices=[("normal", _("First session")), ("resit", _("Resit"))])
    start_date = models.DateField(_("start"))
    deliberated = models.BooleanField(_("deliberated"), default=False)


class ExamMark(SectorModel):
    session = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name="marks")
    unit_registration = models.ForeignKey(UnitRegistration, on_delete=models.CASCADE, related_name="marks")
    score = models.DecimalField(_("exam /20"), max_digits=4, decimal_places=2, null=True, blank=True)
    absent = models.BooleanField(_("absent"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["session", "unit_registration"], name="univ_mark_uniq")]


class Diploma(SectorModel):
    student = models.ForeignKey("omni_school.Student", on_delete=models.PROTECT, related_name="+")
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="diplomas")
    number = models.CharField(_("number"), max_length=40, blank=True)
    awarded_on = models.DateField(_("awarded on"))
    credits = models.PositiveIntegerField(_("credits"))
    mention = models.CharField(_("honours"), max_length=20, blank=True)
    average = models.DecimalField(_("average"), max_digits=4, decimal_places=2, null=True)
