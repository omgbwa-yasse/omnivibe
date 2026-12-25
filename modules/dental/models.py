"""Dental practice (module 51): patients, FDI tooth chart, treatment plans (quote → acceptance → care), recalls."""
from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, money

SURFACES = [("", "—"), ("M", _("Mesial")), ("O", _("Occlusal")), ("D", _("Distal")), ("V", _("Vestibular")),
            ("L", _("Lingual"))]


class DentalPatient(VModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("person"))
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    medical_alerts = models.TextField(_("medical alerts (allergies, anticoagulants…)"), blank=True)
    recall_months = models.PositiveSmallIntegerField(_("check-up every (months)"), default=0)
    last_visit = models.DateField(_("last visit"), null=True, blank=True, editable=False)
    next_recall = models.DateField(_("next check-up"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["contact__name"]

    def __str__(self) -> str:
        return str(self.contact)


class ToothRecord(VModel):
    """State of one tooth (FDI numbering) on the patient's chart."""
    patient = models.ForeignKey(DentalPatient, on_delete=models.CASCADE, related_name="teeth")
    tooth = models.PositiveSmallIntegerField(_("tooth (FDI)"))
    state = models.CharField(_("state"), max_length=10, default="healthy",
                             choices=[("healthy", _("Healthy")), ("caries", _("Caries")), ("filled", _("Filled")),
                                      ("crown", _("Crown")), ("missing", _("Missing")), ("implant", _("Implant")),
                                      ("root_canal", _("Root canal treated"))])
    note = models.CharField(_("note"), max_length=255, blank=True)

    class Meta:
        ordering = ["tooth"]
        constraints = [models.UniqueConstraint(fields=["patient", "tooth"], name="dental_tooth_once")]


class TreatmentPlan(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Quote")
        ACCEPTED = "accepted", _("Accepted by the patient")
        DONE = "done", _("Treatment completed and billed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    patient = models.ForeignKey(DentalPatient, on_delete=models.PROTECT, related_name="plans")
    date = models.DateField(_("date"))
    total = money("total", editable=False)
    accepted_at = models.DateTimeField(null=True, blank=True, editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="dental_plan_number")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class TreatmentItem(VModel):
    plan = models.ForeignKey(TreatmentPlan, on_delete=models.CASCADE, related_name="items")
    tooth = models.PositiveSmallIntegerField(_("tooth (FDI)"), null=True, blank=True)
    surface = models.CharField(_("surface"), max_length=1, choices=SURFACES, blank=True)
    procedure = models.CharField(_("procedure"), max_length=200)
    result_state = models.CharField(_("tooth state after care"), max_length=10, blank=True,
                                    choices=ToothRecord._meta.get_field("state").choices)
    price = money("price")
    done_on = models.DateField(_("done on"), null=True, blank=True)

    class Meta:
        ordering = ["id"]
