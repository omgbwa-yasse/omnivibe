"""Laboratory (module 40): test catalogue with reference ranges, requests, samples, results with flags,
biologist validation (separation of duties), report delivery and billing."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money

SPECIMENS = [("blood", _("Blood")), ("urine", _("Urine")), ("stool", _("Stool")), ("swab", _("Swab")),
             ("csf", _("Cerebrospinal fluid")), ("other", _("Other"))]
SECTIONS = [("haematology", _("Haematology")), ("biochemistry", _("Biochemistry")),
            ("microbiology", _("Microbiology")), ("serology", _("Serology")), ("parasitology", _("Parasitology")),
            ("imaging", _("Imaging"))]


class LabTest(VReference):
    section = models.CharField(_("section"), max_length=14, choices=SECTIONS)
    specimen = models.CharField(_("specimen"), max_length=8, choices=SPECIMENS, default="blood")
    unit = models.CharField(_("unit"), max_length=20, blank=True)
    ref_low = models.DecimalField(_("reference low"), max_digits=12, decimal_places=3, null=True, blank=True)
    ref_high = models.DecimalField(_("reference high"), max_digits=12, decimal_places=3, null=True, blank=True)
    critical_low = models.DecimalField(_("critical low"), max_digits=12, decimal_places=3, null=True, blank=True)
    critical_high = models.DecimalField(_("critical high"), max_digits=12, decimal_places=3, null=True, blank=True)
    ref_text = models.CharField(_("expected result (text)"), max_length=120, blank=True)
    price = money("price")
    turnaround_hours = models.PositiveSmallIntegerField(_("turnaround (hours)"), default=24)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="laboratory_test_code")]


class LabRequest(VModel):
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        COLLECTED = "collected", _("Sample collected")
        ANALYSED = "analysed", _("Results entered")
        VALIDATED = "validated", _("Validated by the biologist")
        DELIVERED = "delivered", _("Report delivered")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("delivered", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    patient = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("patient"))
    prescriber = models.CharField(_("prescriber"), max_length=150, blank=True)
    requested_on = models.DateField(_("requested on"))
    priority = models.CharField(_("priority"), max_length=8, default="routine",
                                choices=[("routine", _("Routine")), ("urgent", _("Urgent"))])
    clinical_info = models.TextField(_("clinical information"), blank=True)
    fasting = models.BooleanField(_("fasting"), default=False)
    collected_at = models.DateTimeField(_("collected at"), null=True, blank=True, editable=False)
    due_at = models.DateTimeField(_("results due at"), null=True, blank=True, editable=False)
    validated_at = models.DateTimeField(_("validated at"), null=True, blank=True, editable=False)
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", editable=False, verbose_name=_("validated by"))
    conclusion = models.TextField(_("biologist conclusion"), blank=True)
    total = money("total", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-requested_on", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="laboratory_request_number")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class LabResult(VModel):
    class Flag(models.TextChoices):
        NORMAL = "N", _("Normal")
        LOW = "L", _("Low")
        HIGH = "H", _("High")
        CRITICAL = "C", _("Critical")
        ABNORMAL = "A", _("Abnormal")

    request = models.ForeignKey(LabRequest, on_delete=models.CASCADE, related_name="results")
    test = models.ForeignKey(LabTest, on_delete=models.PROTECT, related_name="+")
    value = models.DecimalField(_("value"), max_digits=12, decimal_places=3, null=True, blank=True)
    text_value = models.CharField(_("result (text)"), max_length=255, blank=True)
    unit = models.CharField(_("unit"), max_length=20, blank=True, editable=False)
    reference = models.CharField(_("reference range"), max_length=60, blank=True, editable=False)
    flag = models.CharField(_("flag"), max_length=1, choices=Flag.choices, blank=True, editable=False)
    price = money("price", editable=False)
    comment = models.CharField(_("comment"), max_length=255, blank=True)

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["request", "test"], name="laboratory_result_once")]

    @property
    def has_result(self) -> bool:
        return self.value is not None or bool(self.text_value.strip())
