"""Anti-money-laundering pack: watchlists, country risk, customer due diligence with risk rating and periodic
review, operations log, alerts, declaration batches to the financial intelligence unit (docs/)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money

KYC_ORDER = {"none": 0, "simplified": 1, "standard": 2, "enhanced": 3}


class Watchlist(SectorModel):
    """A list screened before each operation: sanctions, politically exposed persons, internal list."""
    class Kind(models.TextChoices):
        SANCTIONS = "sanctions", _("Sanctions")
        PEP = "pep", _("Politically exposed persons")
        INTERNAL = "internal", _("Internal list")

    code = models.SlugField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=150)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    source = models.CharField(_("source"), max_length=255, blank=True, help_text=_("Issuer and URL of the list"))
    updated_on = models.DateField(_("last update"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_aml_watchlist_code")]

    def __str__(self) -> str:
        return self.name


class WatchlistEntry(SectorModel):
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE, related_name="entries")
    name = models.CharField(_("name"), max_length=255)
    normalized_name = models.CharField(max_length=255, editable=False, db_index=True)
    aliases = models.JSONField(_("aliases"), default=list, blank=True)
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    country = models.CharField(_("country"), max_length=2, blank=True)
    reference = models.CharField(_("reference in the list"), max_length=100, blank=True)

    def save(self, *args, **kwargs):
        from .services import normalize
        self.normalized_name = normalize(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class CountryRisk(SectorModel):
    """Jurisdiction under increased monitoring or high risk (FATF lists, national decisions) (RG09)."""
    country = models.CharField(_("country (ISO)"), max_length=2)
    level = models.CharField(_("level"), max_length=10, default="increased",
                             choices=[("increased", _("Increased monitoring")), ("high", _("High risk, call to action"))])
    source = models.CharField(_("source"), max_length=200, blank=True)
    updated_on = models.DateField(_("last update"), null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "country"], name="uniq_aml_country")]

    def __str__(self) -> str:
        return self.country


class CustomerDueDiligence(SectorModel):
    """Know-your-customer file of a contact (common object of module 9)."""
    class Level(models.TextChoices):
        NONE = "none", _("Not identified")
        SIMPLIFIED = "simplified", _("Simplified")
        STANDARD = "standard", _("Standard")
        ENHANCED = "enhanced", _("Enhanced")

    class Risk(models.TextChoices):
        LOW = "low", _("Low")
        MEDIUM = "medium", _("Medium")
        HIGH = "high", _("High")

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    level = models.CharField(_("due diligence level"), max_length=10, choices=Level.choices, default=Level.NONE)
    risk = models.CharField(_("risk"), max_length=6, choices=Risk.choices, default=Risk.LOW)
    is_pep = models.BooleanField(_("politically exposed person"), default=False)
    id_document_type = models.CharField(_("identity document"), max_length=40, blank=True)
    id_document_number = models.CharField(_("document number"), max_length=60, blank=True)
    id_document_expires_on = models.DateField(_("document expiry"), null=True, blank=True)
    funds_origin = models.CharField(_("origin of funds"), max_length=255, blank=True)
    verified_on = models.DateField(_("verified on"), null=True, blank=True)
    country = models.CharField(_("country of residence (ISO)"), max_length=2, blank=True)
    cash_intensive = models.BooleanField(_("cash-intensive activity"), default=False)
    non_face_to_face = models.BooleanField(_("relationship without meeting"), default=False)
    beneficial_owners = models.TextField(_("beneficial owners"), blank=True)
    score = models.PositiveSmallIntegerField(_("risk score"), default=0, editable=False)
    next_review_on = models.DateField(_("next review"), null=True, blank=True, editable=False)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "contact"], name="uniq_aml_cdd_contact")]


class Operation(SectorModel):
    """Operation submitted to `check_operation` (kept for structuring detection and audits)."""
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    amount = money(_("amount"))
    currency = models.CharField(_("currency"), max_length=3)
    is_cash = models.BooleanField(_("cash"), default=True)
    source = models.CharField(_("source"), max_length=120, help_text=_("e.g. money_transfer.transfer:12"))
    allowed = models.BooleanField(_("allowed"), default=True, editable=False)

    class Meta:
        indexes = [models.Index(fields=["entity", "contact", "date"])]


class Alert(SectorModel):
    class Kind(models.TextChoices):
        SANCTIONS = "sanctions", _("Watchlist match")
        PEP = "pep", _("Politically exposed person")
        THRESHOLD = "threshold", _("Cash threshold reached")
        STRUCTURING = "structuring", _("Possible structuring")
        KYC = "kyc", _("Insufficient due diligence")
        COUNTRY = "country", _("High-risk country")

    class State(models.TextChoices):
        OPEN = "open", _("Open")
        REVIEWING = "reviewing", _("Under review")
        REPORTED = "reported", _("Reported to the FIU")
        DISMISSED = "dismissed", _("Dismissed")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN,
                             editable=False)
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    operation = models.ForeignKey(Operation, null=True, blank=True, on_delete=models.PROTECT, related_name="alerts")
    score = models.PositiveSmallIntegerField(_("score"), default=0)
    details = models.JSONField(_("details"), default=dict, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", editable=False)
    reviewed_at = models.DateTimeField(null=True, blank=True, editable=False)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+", editable=False)
    decided_at = models.DateTimeField(null=True, blank=True, editable=False)
    decision_note = models.TextField(_("decision"), blank=True, editable=False)
    report_reference = models.CharField(_("report reference"), max_length=60, blank=True, editable=False)
    batch = models.ForeignKey("DeclarationBatch", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="alerts", editable=False)

    class Meta:
        indexes = [models.Index(fields=["entity", "state"])]


class DeclarationBatch(SectorModel):
    """Periodic declaration to the financial intelligence unit (ANIF / CENTIF): cash operations above the
    threshold of a period (RG11)."""
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Submitted")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    start = models.DateField(_("from"))
    end = models.DateField(_("to"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT, editable=False)
    count = models.PositiveIntegerField(_("operations"), default=0, editable=False)
    total = money(_("total"), editable=False)
    reference = models.CharField(_("reference of the filing"), max_length=60, blank=True, editable=False)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", editable=False)
