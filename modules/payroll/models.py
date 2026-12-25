"""Models of module 32 Paie (docs/06-classes.md).

SD01–SD03 references (items, bases, constants, scales, profiles, grids) are dated and carry their legal
source; SD04–SD05 employee inputs; SD06–SD10 periods, payslips, anomalies, recalls, declarations.
Amounts are Decimal in the entity currency (RG16).
"""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel

MONEY = {"max_digits": 16, "decimal_places": 2, "default": Decimal("0")}


def _code_unique(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"pay_{name}_code_unique")]


class ReferenceModel(OmniModel):
    """Common shape of the references: code per entity, label, archived instead of deleted when used (T6)."""
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    is_system = models.BooleanField(_("delivered by the pack"), default=False, editable=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        abstract = True
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class Validity(models.Model):
    """Dated value with its legal source; `verify` = to be confirmed by a lawyer (01b § 7)."""
    valid_from = models.DateField(_("valid from"))
    valid_to = models.DateField(_("valid until"), null=True, blank=True)
    source = models.CharField(_("legal source"), max_length=255, blank=True)
    verify = models.BooleanField(_("to be verified"), default=False)

    class Meta:
        abstract = True
        ordering = ["-valid_from"]


# ── SD01 Items and bases ────────────────────────────────────────────────────────────────────
class Base(ReferenceModel):
    """Assiette: sum of the items that feed it, optionally capped by a constant (PLAFOND_CNPS)."""
    ceiling_constant = models.CharField(_("ceiling (constant code)"), max_length=30, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("base")
        constraints = _code_unique("base")


class PayItem(ReferenceModel):
    """Rubrique (T1): its nature and order; the computation lives in dated versions."""

    class Kind(models.TextChoices):
        EARNING = "earning", _("Earning")
        DEDUCTION = "deduction", _("Deduction")
        CONTRIBUTION = "contribution", _("Contribution")
        TAX = "tax", _("Tax")
        INFO = "info", _("Information")

    class Rounding(models.TextChoices):
        DEFAULT = "", _("Entity default")
        UNIT = "unit", _("Unit")
        TEN = "ten", _("Ten")
        HUNDRED = "hundred", _("Hundred")
        NONE = "none", _("None")

    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    order = models.PositiveIntegerField(_("computation order"))
    printable = models.BooleanField(_("printed on the payslip"), default=True)
    rounding = models.CharField(_("rounding"), max_length=8, choices=Rounding.choices, blank=True, default="")
    agency = models.ForeignKey("Agency", null=True, blank=True, on_delete=models.PROTECT, related_name="items",
                               verbose_name=_("collecting agency"))

    class Meta(ReferenceModel.Meta):
        ordering = ["order", "code"]
        verbose_name = _("pay item")
        constraints = _code_unique("item")


class PayItemVersion(Validity):
    """Dated definition (RG02). Expressions use the safe language of `formula.py` (RG04).

    Employee amount = `amount` if set, else `base` × `rate` / 100 (when both are set);
    employer amount = `employer_amount` if set, else `base` × `employer_rate` / 100.
    """
    item = models.ForeignKey(PayItem, on_delete=models.CASCADE, related_name="versions")
    base = models.CharField(_("base (expression)"), max_length=500, blank=True)
    rate = models.CharField(_("employee rate % (expression)"), max_length=500, blank=True)
    amount = models.CharField(_("employee amount (expression)"), max_length=1000, blank=True)
    employer_rate = models.CharField(_("employer rate % (expression)"), max_length=500, blank=True)
    employer_amount = models.CharField(_("employer amount (expression)"), max_length=1000, blank=True)
    bases = models.JSONField(_("bases fed"), default=list, blank=True)
    account_debit = models.CharField(_("debit account"), max_length=20, blank=True)
    account_credit = models.CharField(_("credit account"), max_length=20, blank=True)

    class Meta(Validity.Meta):
        verbose_name = _("pay item version")
        constraints = [models.UniqueConstraint(fields=["item", "valid_from"], name="pay_itemversion_unique")]

    def __str__(self) -> str:
        return f"{self.item.code} {self.valid_from}"


# ── SD02 Constants and scales ───────────────────────────────────────────────────────────────
class Constant(ReferenceModel):
    class Unit(models.TextChoices):
        AMOUNT = "amount", _("Amount")
        PERCENT = "percent", _("Percentage")
        NUMBER = "number", _("Number")

    unit = models.CharField(_("unit"), max_length=8, choices=Unit.choices, default=Unit.AMOUNT)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("constant")
        constraints = _code_unique("constant")


class ConstantValue(Validity):
    constant = models.ForeignKey(Constant, on_delete=models.CASCADE, related_name="values")
    value = models.DecimalField(_("value"), max_digits=16, decimal_places=4)

    class Meta(Validity.Meta):
        constraints = [models.UniqueConstraint(fields=["constant", "valid_from"], name="pay_constvalue_unique")]

    def __str__(self) -> str:
        return f"{self.constant.code} {self.valid_from}"


class Scale(ReferenceModel):
    """Barème: progressive (rate per bracket, IRPP) or threshold (amount of the bracket reached, RAV, TDL)."""

    class Mode(models.TextChoices):
        PROGRESSIVE = "progressive", _("Progressive (by bracket)")
        THRESHOLD = "threshold", _("Threshold (amount of the bracket reached)")

    mode = models.CharField(_("mode"), max_length=12, choices=Mode.choices)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("scale")
        constraints = _code_unique("scale")


class ScaleVersion(Validity):
    scale = models.ForeignKey(Scale, on_delete=models.CASCADE, related_name="versions")

    class Meta(Validity.Meta):
        constraints = [models.UniqueConstraint(fields=["scale", "valid_from"], name="pay_scaleversion_unique")]

    def __str__(self) -> str:
        return f"{self.scale.code} {self.valid_from}"


class ScaleBracket(models.Model):
    version = models.ForeignKey(ScaleVersion, on_delete=models.CASCADE, related_name="brackets")
    lower = models.DecimalField(_("from"), max_digits=16, decimal_places=2)
    upper = models.DecimalField(_("up to"), max_digits=16, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField(_("rate %"), max_digits=8, decimal_places=4, default=Decimal("0"))
    amount = models.DecimalField(_("amount"), max_digits=16, decimal_places=2, default=Decimal("0"))

    class Meta:
        ordering = ["lower"]

    def __str__(self) -> str:
        return f"{self.lower}–{self.upper or '∞'}"


# ── SD03 Profiles and grids ─────────────────────────────────────────────────────────────────
class PayProfile(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = _("pay profile")
        constraints = _code_unique("profile")


class PayProfileItem(models.Model):
    profile = models.ForeignKey(PayProfile, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(PayItem, on_delete=models.PROTECT, related_name="profile_lines")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["profile", "item"], name="pay_profileitem_unique")]

    def __str__(self) -> str:
        return f"{self.profile_id} {self.item_id}"


class SalaryGrid(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = _("salary grid")
        constraints = _code_unique("grid")


class GridCell(Validity):
    grid = models.ForeignKey(SalaryGrid, on_delete=models.CASCADE, related_name="cells")
    category = models.CharField(_("category"), max_length=20)
    step = models.CharField(_("step"), max_length=20, blank=True)
    amount = models.DecimalField(_("base salary"), max_digits=16, decimal_places=2)

    class Meta(Validity.Meta):
        constraints = [models.UniqueConstraint(fields=["grid", "category", "step", "valid_from"],
                                               name="pay_gridcell_unique")]

    def __str__(self) -> str:
        return f"{self.category} {self.step} {self.amount}"


# ── SD10 Agencies, declarations, employer registration ──────────────────────────────────────
class Agency(ReferenceModel):
    employer_number = models.CharField(_("employer number at the agency"), max_length=40, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("agency")
        constraints = _code_unique("agency")


class DeclarationType(ReferenceModel):
    """Declaration defined by the pack: columns are item codes (`I:CODE`, employee amount; `E:CODE`, employer
    amount) or base codes (`B:CODE`)."""
    agency = models.ForeignKey(Agency, null=True, blank=True, on_delete=models.PROTECT, related_name="declarations")
    periodicity = models.CharField(_("periodicity"), max_length=10, default="monthly")
    due_day = models.PositiveSmallIntegerField(_("due on day (next month)"), default=15)
    columns = models.JSONField(_("columns"), default=list)

    class Meta(ReferenceModel.Meta):
        verbose_name = _("declaration type")
        constraints = _code_unique("decltype")


class EmployerRegistration(OmniModel):
    """C04 — social and tax regime of the entity (one per entity)."""
    social_number = models.CharField(_("employer social security number"), max_length=40, blank=True)
    tax_id = models.CharField(_("tax identification number"), max_length=40, blank=True)
    family_regime = models.CharField(_("family benefits regime"), max_length=20, blank=True)
    risk_class = models.CharField(_("work accident risk class"), max_length=5, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity"], name="pay_registration_unique")]


# ── SD04 Employee payroll file ──────────────────────────────────────────────────────────────
class PayrollFile(OmniModel):
    employee = models.OneToOneField("omni_hr.Employee", on_delete=models.CASCADE, related_name="payroll_file")
    profile = models.ForeignKey(PayProfile, null=True, blank=True, on_delete=models.PROTECT, related_name="files")
    grid = models.ForeignKey(SalaryGrid, null=True, blank=True, on_delete=models.PROTECT, related_name="files")
    payment_method = models.CharField(_("payment method"), max_length=20, default="transfer")
    excluded_items = models.ManyToManyField(PayItem, blank=True, related_name="+")


class FixedElement(OmniModel):
    """Recurring element of an employee (transport, housing…), dated."""
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="pay_fixed")
    item = models.ForeignKey(PayItem, on_delete=models.PROTECT, related_name="fixed_elements")
    quantity = models.DecimalField(_("quantity"), max_digits=12, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField(_("rate"), max_digits=16, decimal_places=4, null=True, blank=True)
    amount = models.DecimalField(_("amount"), max_digits=16, decimal_places=2, null=True, blank=True)
    valid_from = models.DateField(_("from"))
    valid_to = models.DateField(_("until"), null=True, blank=True)


# ── SD06 Periods ────────────────────────────────────────────────────────────────────────────
class PayPeriod(OmniModel):
    """F09 — open → calculated → validated → closed (docs/05-etats.md)."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CALCULATED = "calculated", _("Calculated")
        VALIDATED = "validated", _("Validated")
        CLOSED = "closed", _("Closed")

    starts_on = models.DateField(_("from"))
    ends_on = models.DateField(_("until"))
    payment_date = models.DateField(_("payment date"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN)
    calculated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                      related_name="+")
    calculated_at = models.DateTimeField(null=True, blank=True)
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+")
    validated_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="+")
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-starts_on"]
        constraints = [models.UniqueConstraint(fields=["entity", "starts_on"], name="pay_period_unique")]

    def __str__(self) -> str:
        return f"{self.starts_on:%Y-%m}"


class VariableElement(OmniModel):
    """F07 / F08 — input of the period: manual, imported, taken over from 33 / 78, or a recall (F14)."""

    class Source(models.TextChoices):
        MANUAL = "manual", _("Entered")
        IMPORT = "import", _("Imported")
        ATTENDANCE = "attendance", _("Time and leave")
        SHIFTS = "shifts", _("Shift planning")
        RECALL = "recall", _("Recall")

    period = models.ForeignKey(PayPeriod, on_delete=models.CASCADE, related_name="variables")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="pay_variables")
    item = models.ForeignKey(PayItem, on_delete=models.PROTECT, related_name="variables")
    quantity = models.DecimalField(_("quantity"), max_digits=12, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField(_("rate"), max_digits=16, decimal_places=4, null=True, blank=True)
    amount = models.DecimalField(_("amount"), max_digits=16, decimal_places=2, null=True, blank=True)
    employer_amount = models.DecimalField(_("employer amount"), max_digits=16, decimal_places=2, null=True,
                                          blank=True)
    source = models.CharField(_("source"), max_length=10, choices=Source.choices, default=Source.MANUAL)
    recall = models.ForeignKey("Recall", null=True, blank=True, on_delete=models.CASCADE, related_name="variables")
    note = models.CharField(_("note"), max_length=255, blank=True)

    class Meta:
        ordering = ["employee_id", "item__order"]
        indexes = [models.Index(fields=["period", "employee"])]


class Payslip(OmniModel):
    class Kind(models.TextChoices):
        NORMAL = "normal", _("Normal")
        FINAL = "final", _("Final settlement")

    period = models.ForeignKey(PayPeriod, on_delete=models.PROTECT, related_name="payslips")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="payslips")
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.NORMAL)
    number = models.CharField(_("number"), max_length=40, blank=True)
    unit_id_at = models.IntegerField(null=True, blank=True)
    situation = models.JSONField(_("contract situation used"), default=dict)
    paid_days = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    gross = models.DecimalField(_("gross"), **MONEY)
    deductions = models.DecimalField(_("employee deductions"), **MONEY)
    net = models.DecimalField(_("net to pay"), **MONEY)
    employer_charges = models.DecimalField(_("employer charges"), **MONEY)
    bases = models.JSONField(default=dict)
    computed_at = models.DateTimeField(null=True, blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    distributed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["employee__last_name"]
        constraints = [models.UniqueConstraint(fields=["period", "employee"], name="pay_payslip_unique")]

    @property
    def employer_cost(self) -> Decimal:
        return self.gross + self.employer_charges


class PayslipLine(models.Model):
    payslip = models.ForeignKey(Payslip, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(PayItem, on_delete=models.PROTECT, related_name="+")
    code = models.CharField(max_length=30)
    label = models.CharField(max_length=150)
    kind = models.CharField(max_length=12)
    order = models.PositiveIntegerField()
    printable = models.BooleanField(default=True)
    base = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField(max_digits=16, decimal_places=4, null=True, blank=True)
    employer_rate = models.DecimalField(max_digits=16, decimal_places=4, null=True, blank=True)
    amount = models.DecimalField(_("employee amount"), **MONEY)
    employer_amount = models.DecimalField(_("employer amount"), **MONEY)
    trace = models.JSONField(default=dict)

    class Meta:
        ordering = ["order", "code"]

    def __str__(self) -> str:
        return f"{self.code} {self.amount}"


class PayAnomaly(OmniModel):
    """F12 — A01–A08."""
    payslip = models.ForeignKey(Payslip, null=True, blank=True, on_delete=models.CASCADE, related_name="anomalies")
    period = models.ForeignKey(PayPeriod, on_delete=models.CASCADE, related_name="anomalies")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="pay_anomalies")
    code = models.CharField(max_length=4)
    blocking = models.BooleanField(default=False)
    message = models.CharField(max_length=300)
    acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                        related_name="+")
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-blocking", "code"]


class Recall(OmniModel):
    """F14 — difference of a closed period, carried by the open period as variables (source = recall)."""
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="pay_recalls")
    origin = models.ForeignKey(PayPeriod, on_delete=models.PROTECT, related_name="recalls_from")
    target = models.ForeignKey(PayPeriod, on_delete=models.PROTECT, related_name="recalls_to")
    reason = models.CharField(_("reason"), max_length=255)
    differences = models.JSONField(default=dict)

    class Meta:
        ordering = ["-created_at"]


class Declaration(OmniModel):
    """F18 — frozen at closing."""
    period = models.ForeignKey(PayPeriod, on_delete=models.PROTECT, related_name="declarations")
    declaration_type = models.ForeignKey(DeclarationType, on_delete=models.PROTECT, related_name="+")
    due_on = models.DateField()
    columns = models.JSONField(default=list)
    rows = models.JSONField(default=list)
    totals = models.JSONField(default=dict)
    filed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["period", "declaration_type"], name="pay_declaration_unique")]
