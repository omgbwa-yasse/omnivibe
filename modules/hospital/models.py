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


# ── Maternity: pregnancies, antenatal visits, deliveries, newborns ───────────────────────────────


class Pregnancy(VModel):
    class Status(models.TextChoices):
        ONGOING = "ongoing", _("Ongoing")
        DELIVERED = "delivered", _("Delivered")
        ENDED = "ended", _("Ended (miscarriage, termination)")

    class Risk(models.TextChoices):
        LOW = "low", _("Low risk")
        HIGH = "high", _("High risk")

    FINAL = ("delivered", "ended")
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="pregnancies")
    last_period = models.DateField(_("first day of last period (LMP)"))
    due_date = models.DateField(_("expected delivery date"), null=True, blank=True, editable=False)
    gravida = models.PositiveSmallIntegerField(_("gravidity (G)"), default=1)
    para = models.PositiveSmallIntegerField(_("parity (P)"), default=0)
    risk = models.CharField(_("risk"), max_length=4, choices=Risk.choices, default=Risk.LOW)
    risk_factors = models.TextField(_("risk factors"), blank=True)
    midwife = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("midwife / follow-up"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ONGOING,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["due_date"]


class AntenatalVisit(VModel):
    pregnancy = models.ForeignKey(Pregnancy, on_delete=models.CASCADE, related_name="visits")
    rank = models.PositiveSmallIntegerField(_("visit number (ANC)"), default=1, editable=False)
    date = models.DateField(_("date"))
    weeks = models.DecimalField(_("gestational age (weeks)"), max_digits=4, decimal_places=1, default=Decimal("0"),
                                editable=False)
    weight = models.DecimalField(_("weight (kg)"), max_digits=5, decimal_places=1, null=True, blank=True)
    blood_pressure = models.CharField(_("blood pressure"), max_length=10, blank=True)
    fundal_height = models.DecimalField(_("fundal height (cm)"), max_digits=4, decimal_places=1, null=True,
                                        blank=True)
    fetal_heart_rate = models.PositiveSmallIntegerField(_("fetal heart rate"), null=True, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    next_visit = models.DateField(_("next visit"), null=True, blank=True)

    class Meta:
        ordering = ["pregnancy_id", "date"]


class Delivery(VModel):
    class Mode(models.TextChoices):
        VAGINAL = "vaginal", _("Vaginal")
        INSTRUMENTAL = "instrumental", _("Instrumental")
        CAESAREAN = "caesarean", _("Caesarean section")

    pregnancy = models.OneToOneField(Pregnancy, on_delete=models.PROTECT, related_name="delivery")
    date = models.DateTimeField(_("date and time"))
    mode = models.CharField(_("mode"), max_length=12, choices=Mode.choices, default=Mode.VAGINAL)
    weeks = models.DecimalField(_("term (weeks)"), max_digits=4, decimal_places=1, default=Decimal("0"),
                                editable=False)
    blood_loss_ml = models.PositiveIntegerField(_("blood loss (ml)"), null=True, blank=True)
    complications = models.TextField(_("complications"), blank=True)
    practitioner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("delivered by"))

    class Meta:
        ordering = ["-date"]


class Newborn(VModel):
    delivery = models.ForeignKey(Delivery, on_delete=models.CASCADE, related_name="newborns")
    sex = models.CharField(_("sex"), max_length=1, choices=Patient.Sex.choices)
    weight_g = models.PositiveIntegerField(_("birth weight (g)"))
    apgar_1 = models.PositiveSmallIntegerField(_("Apgar at 1 min"), null=True, blank=True)
    apgar_5 = models.PositiveSmallIntegerField(_("Apgar at 5 min"), null=True, blank=True)
    alive = models.BooleanField(_("born alive"), default=True)
    patient = models.ForeignKey(Patient, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                editable=False, verbose_name=_("record of the child"))

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(apgar_1__lte=10) & Q(apgar_5__lte=10),
                                              name="hospital_apgar_range")]


# ── Vaccination: vaccines, schedule (EPI), doses given, reminders ───────────────────────────────


class Vaccine(VReference):
    disease = models.CharField(_("diseases prevented"), max_length=200, blank=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="hospital_vaccine_code")]


class ScheduleDose(VModel):
    """Vaccination calendar: dose n of a vaccine due at an age (EPI by default, editable)."""
    vaccine = models.ForeignKey(Vaccine, on_delete=models.CASCADE, related_name="doses")
    dose_number = models.PositiveSmallIntegerField(_("dose"), default=1)
    age_days = models.PositiveIntegerField(_("recommended age (days)"), default=0)
    label = models.CharField(_("label"), max_length=60, blank=True)

    class Meta:
        ordering = ["age_days", "vaccine_id"]
        constraints = [models.UniqueConstraint(fields=["entity", "vaccine", "dose_number"],
                                               name="hospital_schedule_dose")]


class Vaccination(VModel):
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="vaccinations")
    vaccine = models.ForeignKey(Vaccine, on_delete=models.PROTECT, related_name="+")
    dose_number = models.PositiveSmallIntegerField(_("dose"), default=1)
    date = models.DateField(_("date given"))
    lot_number = models.CharField(_("vaccine lot"), max_length=60, blank=True)
    site = models.CharField(_("injection site"), max_length=60, blank=True)
    next_due = models.DateField(_("next dose due"), null=True, blank=True, editable=False)
    given_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+", verbose_name=_("given by"))
    adverse_event = models.TextField(_("adverse event after immunisation"), blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["patient", "vaccine", "dose_number"],
                                               name="hospital_vaccination_dose")]


# ── Medical imaging ─────────────────────────────────────────────────────────────────────────────


class ImagingModality(VReference):
    price = money("default price")

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="hospital_modality_code")]


class ImagingRequest(VModel):
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        SCHEDULED = "scheduled", _("Scheduled")
        PERFORMED = "performed", _("Performed")
        REPORTED = "reported", _("Reported")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("reported", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="imaging")
    encounter = models.ForeignKey(Encounter, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                  verbose_name=_("consultation (billing)"))
    modality = models.ForeignKey(ImagingModality, on_delete=models.PROTECT, related_name="+")
    exam = models.CharField(_("examination"), max_length=200)
    clinical_info = models.TextField(_("clinical information"), blank=True)
    urgent = models.BooleanField(_("urgent"), default=False)
    scheduled_at = models.DateTimeField(_("appointment"), null=True, blank=True)
    performed_at = models.DateTimeField(_("performed at"), null=True, blank=True, editable=False)
    images_url = models.URLField(_("images (PACS link)"), blank=True)
    report = models.TextField(_("report"), blank=True)
    conclusion = models.TextField(_("conclusion"), blank=True)
    radiologist = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", verbose_name=_("radiologist"))
    reported_at = models.DateTimeField(_("reported at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-id"]


# ── Operating theatre ───────────────────────────────────────────────────────────────────────────


class OperatingRoom(VReference):
    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="hospital_room_code")]


class Surgery(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="surgeries")
    admission = models.ForeignKey(Admission, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    room = models.ForeignKey(OperatingRoom, on_delete=models.PROTECT, related_name="surgeries")
    procedure = models.CharField(_("procedure"), max_length=200)
    planned_at = models.DateTimeField(_("planned at"))
    planned_minutes = models.PositiveIntegerField(_("planned duration (min)"), default=60)
    surgeon = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("surgeon"))
    anaesthetist = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("anaesthetist"))
    team = models.CharField(_("other team members"), max_length=255, blank=True)
    anaesthesia = models.CharField(_("anaesthesia"), max_length=12, blank=True,
                                   choices=[("general", _("General")), ("spinal", _("Spinal / epidural")),
                                            ("local", _("Local")), ("sedation", _("Sedation"))])
    asa_score = models.PositiveSmallIntegerField(_("ASA score"), null=True, blank=True)
    sign_in = models.BooleanField(_("WHO checklist: sign in (before induction)"), default=False)
    time_out = models.BooleanField(_("WHO checklist: time out (before incision)"), default=False)
    sign_out = models.BooleanField(_("WHO checklist: sign out (before leaving)"), default=False)
    started_at = models.DateTimeField(_("started at"), null=True, blank=True, editable=False)
    ended_at = models.DateTimeField(_("ended at"), null=True, blank=True, editable=False)
    operative_report = models.TextField(_("operative report"), blank=True)
    complications = models.TextField(_("complications"), blank=True)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["planned_at"]
        constraints = [models.CheckConstraint(condition=Q(asa_score__isnull=True) | Q(asa_score__gte=1,
                                                                                    asa_score__lte=6),
                                              name="hospital_asa_range")]
