"""Employee file (SD03, SD04). State changes go through `services` only."""
from __future__ import annotations

import datetime as dt

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, Unit

from .reference import EmployeeType, Job

SENSITIVE_FIELDS = ("social_security_number", "id_type", "id_number", "id_expires_on", "bank_name", "bank_account",
                    "mobile_money", "birth_place", "marital_status", "rehireable", "rehire_note")


class Employee(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PROBATION = "probation", _("On probation")
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")
        LEFT = "left", _("Left")

    class Sex(models.TextChoices):          # ISO/IEC 5218
        MALE = "1", _("Male")
        FEMALE = "2", _("Female")

    class Marital(models.TextChoices):
        SINGLE = "single", _("Single")
        MARRIED = "married", _("Married")
        DIVORCED = "divorced", _("Divorced")
        WIDOWED = "widowed", _("Widowed")
        PARTNER = "partner", _("Civil partnership")

    class Education(models.TextChoices):
        NONE = "none", _("None")
        PRIMARY = "primary", _("Primary")
        SECONDARY = "secondary", _("Secondary")
        BACCALAUREATE = "bac", _("Baccalaureate")
        BACHELOR = "bachelor", _("Bachelor")
        MASTER = "master", _("Master")
        DOCTORATE = "doctorate", _("Doctorate")

    number = models.CharField(_("employee number"), max_length=40, editable=False)
    employee_type = models.ForeignKey(EmployeeType, on_delete=models.PROTECT, related_name="employees",
                                      verbose_name=_("employee type"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    last_name = models.CharField(_("last name"), max_length=100)
    first_names = models.CharField(_("first names"), max_length=150, blank=True)
    usage_name = models.CharField(_("usage name"), max_length=100, blank=True)
    sex = models.CharField(_("sex"), max_length=1, choices=Sex.choices)
    birth_date = models.DateField(_("birth date"))
    birth_place = models.CharField(_("birth place"), max_length=120, blank=True)
    nationality = models.CharField(_("nationality"), max_length=2, help_text="ISO 3166-1 alpha-2")
    second_nationality = models.CharField(_("second nationality"), max_length=2, blank=True)
    marital_status = models.CharField(_("marital status"), max_length=10, choices=Marital.choices, blank=True)
    education_level = models.CharField(_("education level"), max_length=10, choices=Education.choices, blank=True)
    languages = models.CharField(_("languages"), max_length=100, blank=True)
    address = models.TextField(_("address"), blank=True)
    phone = models.CharField(_("phone"), max_length=20, blank=True)
    personal_email = models.EmailField(_("personal email"), blank=True)
    work_email = models.EmailField(_("work email"), blank=True)
    work_phone = models.CharField(_("work phone"), max_length=20, blank=True)
    # Sensitive (hr.view_sensitive)
    social_security_number = models.CharField(_("social security number"), max_length=30, blank=True)
    id_type = models.CharField(_("identity document"), max_length=30, blank=True)
    id_number = models.CharField(_("identity document number"), max_length=40, blank=True)
    id_expires_on = models.DateField(_("identity document expiry"), null=True, blank=True)
    bank_name = models.CharField(_("bank"), max_length=100, blank=True)
    bank_account = models.CharField(_("bank account / IBAN"), max_length=40, blank=True)
    mobile_money = models.CharField(_("mobile money number"), max_length=20, blank=True)
    # Current situation, kept by the services (denormalised for scope filters and lists)
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="hr_employees",
                             editable=False, verbose_name=_("unit"))
    job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.PROTECT, related_name="employees",
                            editable=False, verbose_name=_("job"))
    hired_on = models.DateField(_("hired on"), null=True, blank=True, editable=False)
    seniority_from = models.DateField(_("seniority from"), null=True, blank=True, editable=False)
    left_on = models.DateField(_("left on"), null=True, blank=True, editable=False)
    rehireable = models.BooleanField(_("rehireable"), null=True, blank=True, editable=False)
    rehire_note = models.TextField(_("rehire note"), blank=True, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="hr_employee", verbose_name=_("user account"))
    party_id = models.CharField(max_length=64, blank=True, help_text="contacts.Party id (module 9), optional")
    metadata = models.JSONField(_("additional fields"), default=dict, blank=True)
    tags = models.JSONField(_("tags"), default=list, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True, editable=False)
    anonymized_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("employee")
        verbose_name_plural = _("employees")
        ordering = ["last_name", "first_names"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="hr_employee_number_unique"),
            models.CheckConstraint(condition=~Q(status="left") | Q(left_on__isnull=False), name="hr_left_has_date"),
        ]
        indexes = [
            models.Index(fields=["entity", "status"]),
            models.Index(fields=["entity", "unit", "status"]),
            models.Index(fields=["entity", "last_name"]),
            models.Index(fields=["social_security_number"]),
        ]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.number})"

    @property
    def full_name(self) -> str:
        return " ".join(p for p in (self.last_name.upper(), self.first_names) if p)

    def age_on(self, on: dt.date) -> int:
        b = self.birth_date
        return on.year - b.year - ((on.month, on.day) < (b.month, b.day))

    @property
    def is_working(self) -> bool:
        return self.status in (self.Status.PROBATION, self.Status.ACTIVE, self.Status.SUSPENDED)


class Dependent(OmniModel):
    class Relation(models.TextChoices):
        SPOUSE = "spouse", _("Spouse")
        CHILD = "child", _("Child")
        OTHER = "other", _("Other dependant")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="dependents")
    relation = models.CharField(_("relation"), max_length=10, choices=Relation.choices)
    last_name = models.CharField(_("last name"), max_length=100)
    first_names = models.CharField(_("first names"), max_length=150, blank=True)
    sex = models.CharField(_("sex"), max_length=1, choices=Employee.Sex.choices, blank=True)
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    dependent_from = models.DateField(_("dependant from"), null=True, blank=True)
    dependent_until = models.DateField(_("dependant until"), null=True, blank=True)
    in_school = models.BooleanField(_("in school"), default=False)
    disabled = models.BooleanField(_("disability"), default=False)

    class Meta:
        verbose_name = _("dependant")
        ordering = ["relation", "birth_date"]

    def __str__(self) -> str:
        return f"{self.last_name} {self.first_names}".strip()


class EmergencyContact(OmniModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="emergency_contacts")
    name = models.CharField(_("name"), max_length=150)
    relation = models.CharField(_("relation"), max_length=60, blank=True)
    phone = models.CharField(_("phone"), max_length=20)
    party_id = models.CharField(max_length=64, blank=True)

    class Meta:
        verbose_name = _("emergency contact")

    def __str__(self) -> str:
        return self.name
