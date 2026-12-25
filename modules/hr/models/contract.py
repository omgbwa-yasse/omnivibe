"""Contracts, amendments and suspensions (SD05). Amendments are the dated versions of a contract."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, Position, Unit

from .employee import Employee
from .reference import CollectiveAgreement, ContractType, Job, PayGrade, SuspensionReason


class Contract(OmniModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SIGNED = "signed", _("Signed")
        ACTIVE = "active", _("In force")
        TERMINATED = "terminated", _("Terminated")
        CANCELLED = "cancelled", _("Cancelled")

    class Probation(models.TextChoices):
        NONE = "none", _("No probation")
        RUNNING = "running", _("Running")
        CONFIRMED = "confirmed", _("Confirmed")
        BROKEN = "broken", _("Broken off")

    OPEN = (Status.DRAFT, Status.SIGNED, Status.ACTIVE)

    number = models.CharField(_("number"), max_length=40, editable=False)
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="contracts")
    contract_type = models.ForeignKey(ContractType, on_delete=models.PROTECT, verbose_name=_("contract type"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    starts_on = models.DateField(_("start"))
    ends_on = models.DateField(_("end"), null=True, blank=True)
    job = models.ForeignKey(Job, on_delete=models.PROTECT, verbose_name=_("job"))
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="+", verbose_name=_("unit"))
    position = models.ForeignKey(Position, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("position"))
    work_location = models.CharField(_("place of work"), max_length=150, blank=True)
    agreement = models.ForeignKey(CollectiveAgreement, null=True, blank=True, on_delete=models.PROTECT,
                                  verbose_name=_("collective agreement"))
    category = models.CharField(_("category"), max_length=20, blank=True)
    step = models.CharField(_("step"), max_length=20, blank=True)
    base_salary = models.DecimalField(_("base salary"), max_digits=14, decimal_places=2)
    currency = models.CharField(_("currency"), max_length=3)
    weekly_hours = models.DecimalField(_("weekly hours"), max_digits=5, decimal_places=2)
    probation_end = models.DateField(_("end of probation"), null=True, blank=True)
    probation_renewals = models.PositiveSmallIntegerField(default=0, editable=False)
    probation_status = models.CharField(max_length=10, choices=Probation.choices, default=Probation.NONE,
                                        editable=False)
    clauses = models.TextField(_("particular clauses"), blank=True)
    signed_on = models.DateField(_("signed on"), null=True, blank=True, editable=False)
    visa_date = models.DateField(_("visa date"), null=True, blank=True)
    visa_reference = models.CharField(_("visa reference"), max_length=60, blank=True)
    renewal_of = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="renewals",
                                   editable=False)
    terminated_on = models.DateField(null=True, blank=True, editable=False)
    termination_note = models.CharField(max_length=200, blank=True, editable=False)
    cancel_reason = models.TextField(blank=True, editable=False)
    file = models.FileField(upload_to="hr/contracts/%Y/", blank=True, editable=False)

    class Meta:
        verbose_name = _("contract")
        verbose_name_plural = _("contracts")
        ordering = ["-starts_on"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="hr_contract_number_unique"),
            models.CheckConstraint(condition=Q(ends_on__isnull=True) | Q(ends_on__gte=models.F("starts_on")),
                                   name="hr_contract_dates"),
            models.CheckConstraint(condition=Q(base_salary__gte=0), name="hr_contract_salary_positive"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["employee", "status"]),
                   models.Index(fields=["entity", "ends_on"])]

    def __str__(self) -> str:
        return self.number

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN


class ContractAmendment(OmniModel):
    class Kind(models.TextChoices):
        SALARY = "salary", _("Salary")
        GRADE = "grade", _("Category / step")
        JOB = "job", _("Job / unit")
        HOURS = "hours", _("Working time")
        EXTENSION = "extension", _("Extension")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        APPROVED = "approved", _("Approved")
        SIGNED = "signed", _("Signed")
        APPLIED = "applied", _("Applied")
        CANCELLED = "cancelled", _("Cancelled")

    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="amendments")
    number = models.CharField(_("number"), max_length=50, editable=False)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    effective_on = models.DateField(_("effective on"))
    base_salary = models.DecimalField(_("new base salary"), max_digits=14, decimal_places=2, null=True, blank=True)
    category = models.CharField(_("new category"), max_length=20, blank=True)
    step = models.CharField(_("new step"), max_length=20, blank=True)
    job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    position = models.ForeignKey(Position, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    weekly_hours = models.DecimalField(_("new weekly hours"), max_digits=5, decimal_places=2, null=True, blank=True)
    ends_on = models.DateField(_("new end date"), null=True, blank=True)
    note = models.TextField(_("note"), blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", editable=False)
    signed_on = models.DateField(null=True, blank=True, editable=False)
    applied_at = models.DateTimeField(null=True, blank=True, editable=False)
    retroactive = models.BooleanField(default=False, editable=False)
    movement_id = models.UUIDField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("amendment")
        ordering = ["effective_on", "created_at"]
        indexes = [models.Index(fields=["entity", "status", "effective_on"])]

    def __str__(self) -> str:
        return self.number


class ContractSuspension(OmniModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("In progress")
        ENDED = "ended", _("Ended")

    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name="suspensions")
    reason = models.ForeignKey(SuspensionReason, on_delete=models.PROTECT, verbose_name=_("reason"))
    starts_on = models.DateField(_("start"))
    planned_end = models.DateField(_("planned end"), null=True, blank=True)
    ended_on = models.DateField(_("ended on"), null=True, blank=True, editable=False)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.ACTIVE, editable=False)
    note = models.TextField(_("note"), blank=True)

    class Meta:
        verbose_name = _("suspension")
        ordering = ["-starts_on"]


__all__ = ["Contract", "ContractAmendment", "ContractSuspension", "PayGrade"]
