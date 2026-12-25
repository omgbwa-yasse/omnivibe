"""Financial compliance pack: loan classification scale, usury rates by category and period, prudential norms
and periodic prudential statements."""
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class LoanClass(SectorModel):
    """One class of the scale. The class of a loan is the one whose day range holds its arrears."""
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=100)
    min_days = models.PositiveIntegerField(_("from (days past due)"))
    max_days = models.PositiveIntegerField(_("to (days past due)"), null=True, blank=True,
                                           help_text=_("Empty = no upper bound"))
    provision_rate = models.DecimalField(_("provision rate %"), max_digits=5, decimal_places=2)
    is_non_performing = models.BooleanField(_("non-performing"), default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "min_days"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "code"], name="uniq_fin_loanclass_code"),
            models.CheckConstraint(condition=models.Q(provision_rate__gte=0, provision_rate__lte=100),
                                   name="fin_loanclass_rate_range"),
        ]

    def __str__(self) -> str:
        return self.name


class UsuryRate(SectorModel):
    """Usury rate published by the monetary authority for a category of credit and a period (RG04)."""
    CATEGORIES = [("all", _("Every credit")), ("consumer", _("Consumer credit")), ("business", _("Business credit")),
                  ("microcredit", _("Microcredit")), ("overdraft", _("Overdraft"))]
    category = models.CharField(_("category"), max_length=12, choices=CATEGORIES, default="all")
    valid_from = models.DateField(_("valid from"))
    rate = models.DecimalField(_("annual rate %"), max_digits=6, decimal_places=2)
    source = models.CharField(_("source (notice, publication)"), max_length=200, blank=True)

    class Meta:
        ordering = ["category", "-valid_from"]
        constraints = [models.UniqueConstraint(fields=["entity", "category", "valid_from"], name="uniq_fin_usury")]


class PrudentialNorm(SectorModel):
    """Prudential ratio with its limit (solvency, liquidity, transformation, risk concentration, insiders…)."""
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    kind = models.CharField(_("limit kind"), max_length=3, choices=[("min", _("Minimum")), ("max", _("Maximum"))])
    limit = models.DecimalField(_("limit %"), max_digits=8, decimal_places=2)
    numerator = models.CharField(_("numerator"), max_length=150, blank=True)
    denominator = models.CharField(_("denominator"), max_length=150, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_fin_norm_code")]

    def __str__(self) -> str:
        return self.name


class PrudentialReport(SectorModel):
    """Periodic prudential statement: the ratios of a closing date, validated then filed (RG07)."""
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        VALIDATED = "validated", _("Validated")
        FILED = "filed", _("Filed")

    period_end = models.DateField(_("closing date"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT, editable=False)
    complies = models.BooleanField(_("every ratio complies"), default=False, editable=False)
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="+", editable=False)
    filing_reference = models.CharField(_("filing reference"), max_length=80, blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "period_end"], name="uniq_fin_report_period")]


class PrudentialLine(SectorModel):
    report = models.ForeignKey(PrudentialReport, on_delete=models.CASCADE, related_name="lines")
    norm = models.ForeignKey(PrudentialNorm, on_delete=models.PROTECT, related_name="+")
    numerator_value = models.DecimalField(_("numerator"), max_digits=18, decimal_places=2, default=0)
    denominator_value = models.DecimalField(_("denominator"), max_digits=18, decimal_places=2, default=0)
    value = models.DecimalField(_("ratio %"), max_digits=10, decimal_places=2, default=0, editable=False)
    limit = models.DecimalField(_("limit %"), max_digits=8, decimal_places=2, default=0, editable=False)
    complies = models.BooleanField(_("complies"), default=False, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["report", "norm"], name="uniq_fin_line")]
