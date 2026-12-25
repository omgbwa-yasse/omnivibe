"""Reference data of module 31 (docs/06-classes.md, SD01, SD02, SD05, SD08, SD09, SD10).

Delivered by `defaults.py` from the country pack, then owned by the client. A used reference is
archived (`is_active = False`), never deleted (RG31, guards.py).
"""
from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel


class ReferenceModel(OmniModel):
    """Pattern T1/T11: code unique in the entity, system rows delivered by the pack."""
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    is_system = models.BooleanField(_("delivered by the pack"), default=False, editable=False)
    is_active = models.BooleanField(_("active"), default=True)
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        abstract = True
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


def _unique_code(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"hr_{name}_code_unique")]


class JobFamily(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = _("job family")
        verbose_name_plural = _("job families")
        constraints = _unique_code("jobfamily")


class Job(ReferenceModel):
    """Generic occupation with its ISCO-08 code (N7)."""
    family = models.ForeignKey(JobFamily, null=True, blank=True, on_delete=models.PROTECT, related_name="jobs",
                               verbose_name=_("family"))
    isco_code = models.CharField(_("ISCO-08 code"), max_length=4, blank=True)
    default_category = models.CharField(_("default category"), max_length=20, blank=True)
    description = models.TextField(_("description"), blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("job")
        verbose_name_plural = _("jobs")
        constraints = _unique_code("job")


class CollectiveAgreement(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = _("collective agreement")
        verbose_name_plural = _("collective agreements")
        constraints = _unique_code("agreement")


class PayGrade(OmniModel):
    """Category × step → minimum salary, dated (RG02, RG03). A revaluation adds rows; old rows stay."""
    agreement = models.ForeignKey(CollectiveAgreement, on_delete=models.PROTECT, related_name="grades",
                                  verbose_name=_("collective agreement"))
    category = models.CharField(_("category"), max_length=20)
    step = models.CharField(_("step"), max_length=20, blank=True)
    minimum_salary = models.DecimalField(_("minimum salary"), max_digits=14, decimal_places=2)
    currency = models.CharField(_("currency"), max_length=3)
    effective_from = models.DateField(_("effective from"))
    next_step = models.CharField(_("next step"), max_length=20, blank=True)
    next_step_after_months = models.PositiveSmallIntegerField(_("months before next step"), null=True, blank=True)
    is_system = models.BooleanField(default=False, editable=False)

    class Meta:
        verbose_name = _("pay grade")
        verbose_name_plural = _("pay grades")
        ordering = ["category", "step", "-effective_from"]
        constraints = [
            models.UniqueConstraint(fields=["agreement", "category", "step", "effective_from"],
                                    name="hr_paygrade_unique_date"),
            models.CheckConstraint(condition=Q(minimum_salary__gte=0), name="hr_paygrade_positive"),
        ]

    def __str__(self) -> str:
        return f"{self.category}{self.step} ({self.effective_from:%d/%m/%Y})"


class EmployeeType(ReferenceModel):
    """Salarié, stagiaire, apprenti, journalier… carries required documents and metadata (T1, T2)."""
    class Meta(ReferenceModel.Meta):
        verbose_name = _("employee type")
        verbose_name_plural = _("employee types")
        constraints = _unique_code("employeetype")


class ContractType(ReferenceModel):
    class Kind(models.TextChoices):
        PERMANENT = "permanent", _("Permanent")
        FIXED_TERM = "fixed_term", _("Fixed term")
        TEMPORARY = "temporary", _("Temporary work")
        APPRENTICESHIP = "apprenticeship", _("Apprenticeship")
        INTERNSHIP = "internship", _("Internship")

    kind = models.CharField(_("kind"), max_length=16, choices=Kind.choices)
    max_duration_months = models.PositiveSmallIntegerField(_("maximum duration (months)"), null=True, blank=True)
    max_renewals = models.PositiveSmallIntegerField(_("maximum renewals"), null=True, blank=True)
    requires_visa = models.BooleanField(_("visa required"), default=False)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("contract type")
        verbose_name_plural = _("contract types")
        constraints = _unique_code("contracttype")

    @property
    def has_end(self) -> bool:
        return self.kind != self.Kind.PERMANENT


class ProbationRule(OmniModel):
    contract_type = models.ForeignKey(ContractType, on_delete=models.CASCADE, related_name="probation_rules")
    category = models.CharField(_("category"), max_length=20, blank=True, help_text=_("Blank = every category"))
    max_months = models.PositiveSmallIntegerField(_("maximum length (months)"))
    max_renewals = models.PositiveSmallIntegerField(_("maximum renewals"), default=0)

    class Meta:
        verbose_name = _("probation rule")
        constraints = [models.UniqueConstraint(fields=["contract_type", "category"], name="hr_probation_unique")]


class NoticeRule(OmniModel):
    category = models.CharField(_("category"), max_length=20, blank=True, help_text=_("Blank = every category"))
    min_seniority_months = models.PositiveSmallIntegerField(_("from seniority (months)"), default=0)
    notice_days = models.PositiveSmallIntegerField(_("notice (days)"))

    class Meta:
        verbose_name = _("notice rule")
        ordering = ["category", "min_seniority_months"]
        constraints = [models.UniqueConstraint(fields=["entity", "category", "min_seniority_months"],
                                               name="hr_notice_unique")]


class SuspensionReason(ReferenceModel):
    protected = models.BooleanField(_("protects from dismissal"), default=False)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("suspension reason")
        constraints = _unique_code("suspensionreason")


class ExitReason(ReferenceModel):
    requires_notice = models.BooleanField(_("notice applies"), default=True)
    requires_motive = models.BooleanField(_("written motive required"), default=False)
    severance_eligible = models.BooleanField(_("severance pay"), default=False)
    allowed_when_protected = models.BooleanField(_("allowed during a protected suspension"), default=True)
    is_dismissal = models.BooleanField(_("dismissal (approval and separation of duties)"), default=False)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("exit reason")
        constraints = _unique_code("exitreason")


class DocumentType(ReferenceModel):
    has_expiry = models.BooleanField(_("has an expiry date"), default=False)
    confidential = models.BooleanField(_("confidential"), default=False)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("document type")
        constraints = _unique_code("documenttype")


class DocumentRequirement(OmniModel):
    """Which document is required for whom (RG15, RG26). Blank criteria = everybody."""
    document_type = models.ForeignKey(DocumentType, on_delete=models.CASCADE, related_name="requirements")
    employee_type = models.ForeignKey(EmployeeType, null=True, blank=True, on_delete=models.CASCADE)
    contract_type = models.ForeignKey(ContractType, null=True, blank=True, on_delete=models.CASCADE)
    foreigners_only = models.BooleanField(_("foreigners only"), default=False)
    minors_only = models.BooleanField(_("minors only"), default=False)
    blocking = models.BooleanField(_("blocks the signature"), default=False)

    class Meta:
        verbose_name = _("required document")


class ChecklistTemplate(ReferenceModel):
    class Kind(models.TextChoices):
        ONBOARDING = "onboarding", _("Onboarding")
        OFFBOARDING = "offboarding", _("Offboarding")

    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    employee_type = models.ForeignKey(EmployeeType, null=True, blank=True, on_delete=models.PROTECT,
                                      help_text=_("Blank = every type"))

    class Meta(ReferenceModel.Meta):
        verbose_name = _("checklist template")
        constraints = _unique_code("checklist")


class ChecklistTemplateItem(models.Model):
    template = models.ForeignKey(ChecklistTemplate, on_delete=models.CASCADE, related_name="items")
    code = models.CharField(max_length=40, blank=True)
    label = models.CharField(_("label"), max_length=200)
    due_days = models.SmallIntegerField(_("due (days after the date)"), default=0)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.label


class MetadataDefinition(OmniModel):
    """Field defined by the administrator for an employee type (pattern T2, F21)."""
    class DataType(models.TextChoices):
        TEXT = "text", _("Text")
        INTEGER = "integer", _("Whole number")
        DECIMAL = "decimal", _("Number")
        DATE = "date", _("Date")
        BOOLEAN = "boolean", _("Yes / no")
        CHOICE = "choice", _("Choice")

    employee_type = models.ForeignKey(EmployeeType, on_delete=models.CASCADE, related_name="metadata")
    code = models.SlugField(_("code"), max_length=40)
    label = models.CharField(_("label"), max_length=100)
    data_type = models.CharField(_("type"), max_length=10, choices=DataType.choices, default=DataType.TEXT)
    required = models.BooleanField(_("required"), default=False)
    choices = models.JSONField(_("choices"), default=list, blank=True)
    searchable = models.BooleanField(_("searchable"), default=False)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = _("metadata field")
        ordering = ["order", "label"]
        constraints = [models.UniqueConstraint(fields=["employee_type", "code"], name="hr_metadata_unique")]

    def __str__(self) -> str:
        return self.label
