"""Hospital / clinic (module 39): patients, wards and beds, consultations, prescriptions,
admissions, medical acts and their billing (patient share and insurer share)."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money


class Patient(VModel):
    class Sex(models.TextChoices):
        FEMALE = "f", _("Female")
        MALE = "m", _("Male")
        OTHER = "x", _("Other")

    number = models.CharField(_("medical record number"), max_length=40, blank=True, editable=False)
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("person"))
    birth_date = models.DateField(_("birth date"))
    sex = models.CharField(_("sex"), max_length=1, choices=Sex.choices)
    blood_group = models.CharField(_("blood group"), max_length=3, blank=True,
                                   choices=[(g, g) for g in ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")])
    allergies = models.TextField(_("known allergies"), blank=True)
    emergency_contact = models.CharField(_("emergency contact"), max_length=200, blank=True)
    insurer = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("insurer"))
    policy_number = models.CharField(_("policy number"), max_length=60, blank=True)
    coverage_percent = models.DecimalField(_("insurer coverage (%)"), max_digits=5, decimal_places=2,
                                           default=Decimal("0"))

    class Meta:
        ordering = ["number"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="hospital_patient_number"),
                       models.CheckConstraint(condition=Q(coverage_percent__gte=0, coverage_percent__lte=100),
                                              name="hospital_coverage_range")]

    def __str__(self) -> str:
        return f"{self.number} {self.contact}".strip()


class Ward(VReference):
    kind = models.CharField(_("kind"), max_length=10, default="ward",
                            choices=[("ward", _("Ward")), ("emergency", _("Emergency")), ("icu", _("Intensive care")),
                                     ("outpatient", _("Outpatient"))])
    day_rate = money("daily bed rate")

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="hospital_ward_code")]


class Bed(VModel):
    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        OCCUPIED = "occupied", _("Occupied")
        CLEANING = "cleaning", _("To be cleaned")
        CLOSED = "closed", _("Closed")

    ward = models.ForeignKey(Ward, on_delete=models.PROTECT, related_name="beds")
    code = models.CharField(_("bed"), max_length=20)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.AVAILABLE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["ward", "code"]
        constraints = [models.UniqueConstraint(fields=["entity", "ward", "code"], name="hospital_bed_code")]

    def __str__(self) -> str:
        return f"{self.ward} {self.code}"


class Encounter(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("In progress")
        CLOSED = "closed", _("Closed")
        BILLED = "billed", _("Billed")
        CANCELLED = "cancelled", _("Cancelled")

    class Kind(models.TextChoices):
        OUTPATIENT = "outpatient", _("Consultation")
        EMERGENCY = "emergency", _("Emergency")
        FOLLOWUP = "followup", _("Follow-up")

    FINAL = ("billed", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="encounters")
    date = models.DateField(_("date"))
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.OUTPATIENT)
    practitioner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("practitioner"))
    reason = models.TextField(_("reason for visit"))
    temperature = models.DecimalField(_("temperature (°C)"), max_digits=4, decimal_places=1, null=True, blank=True)
    blood_pressure = models.CharField(_("blood pressure"), max_length=10, blank=True)
    pulse = models.PositiveSmallIntegerField(_("pulse (bpm)"), null=True, blank=True)
    weight = models.DecimalField(_("weight (kg)"), max_digits=5, decimal_places=1, null=True, blank=True)
    examination = models.TextField(_("clinical examination"), blank=True)
    diagnosis = models.TextField(_("diagnosis"), blank=True)
    icd10 = models.CharField(_("ICD-10 code"), max_length=8, blank=True)
    total = money("total", editable=False)
    insurer_share = money("insurer share", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    closed_at = models.DateTimeField(null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="hospital_encounter_number")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Admission(VModel):
    class Status(models.TextChoices):
        ADMITTED = "admitted", _("Hospitalised")
        DISCHARGED = "discharged", _("Discharged")
        BILLED = "billed", _("Billed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("billed", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="admissions")
    bed = models.ForeignKey(Bed, on_delete=models.PROTECT, related_name="admissions")
    admitted_on = models.DateField(_("admitted on"))
    reason = models.TextField(_("reason for admission"))
    practitioner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("attending practitioner"))
    discharged_on = models.DateField(_("discharged on"), null=True, blank=True, editable=False)
    discharge_summary = models.TextField(_("discharge summary"), blank=True)
    total = money("total", editable=False)
    insurer_share = money("insurer share", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ADMITTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-admitted_on"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                    name="hospital_admission_number"),
            models.UniqueConstraint(fields=["patient"], condition=Q(status="admitted"),
                                    name="hospital_one_open_admission"),
        ]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Prescription(VModel):
    encounter = models.ForeignKey(Encounter, on_delete=models.CASCADE, related_name="prescriptions")
    drug = models.CharField(_("medicine"), max_length=200)
    dosage = models.CharField(_("dosage"), max_length=200)
    duration_days = models.PositiveSmallIntegerField(_("duration (days)"), default=1)
    instructions = models.CharField(_("instructions"), max_length=255, blank=True)
    allergy_override = models.BooleanField(_("allergy risk accepted by the practitioner"), default=False)

    class Meta:
        ordering = ["id"]


class MedicalAct(VModel):
    class Kind(models.TextChoices):
        CONSULTATION = "consultation", _("Consultation")
        PROCEDURE = "procedure", _("Procedure")
        EXAM = "exam", _("Examination")
        DRUG = "drug", _("Medicine")
        STAY = "stay", _("Hospital stay")

    encounter = models.ForeignKey(Encounter, null=True, blank=True, on_delete=models.CASCADE, related_name="acts")
    admission = models.ForeignKey(Admission, null=True, blank=True, on_delete=models.CASCADE, related_name="acts")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("catalogue item"))
    description = models.CharField(_("description"), max_length=255)
    date = models.DateField(_("date"))
    quantity = models.DecimalField(_("quantity"), max_digits=10, decimal_places=2, default=Decimal("1"))
    unit_price = money("unit price")
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("performed by"))

    class Meta:
        ordering = ["date", "id"]
        constraints = [models.CheckConstraint(
            condition=Q(encounter__isnull=False, admission__isnull=True) | Q(encounter__isnull=True,
                                                                            admission__isnull=False),
            name="hospital_act_one_parent")]

    @property
    def amount(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))
