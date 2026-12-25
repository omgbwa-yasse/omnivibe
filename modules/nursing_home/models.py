"""Nursing home (module 107): rooms, residents (dependency level), care plans, medication schedule and
administration log, monthly billing of the families."""
from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, money


class Room(VModel):
    code = models.CharField(_("room"), max_length=20)
    capacity = models.PositiveSmallIntegerField(_("beds"), default=1)
    monthly_rate = money("monthly accommodation rate")

    class Meta:
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="nh_room_code")]

    def __str__(self) -> str:
        return self.code


class Resident(VModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Resident")
        HOSPITALISED = "hospitalised", _("Temporarily in hospital")
        LEFT = "left", _("Left")

    FINAL = ("left",)
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("person"))
    payer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("payer (family, guardian)"))
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="residents")
    birth_date = models.DateField(_("birth date"))
    admitted_on = models.DateField(_("admitted on"))
    dependency = models.PositiveSmallIntegerField(_("dependency level (GIR 1 = highest, 6 = autonomous)"), default=6)
    care_fee = money("monthly care fee")
    diet = models.CharField(_("diet"), max_length=150, blank=True)
    allergies = models.TextField(_("known allergies"), blank=True)
    emergency_contact = models.CharField(_("emergency contact"), max_length=200, blank=True)
    left_on = models.DateField(_("left on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["contact__name"]
        constraints = [models.CheckConstraint(condition=Q(dependency__gte=1, dependency__lte=6),
                                              name="nh_gir_range")]

    def __str__(self) -> str:
        return str(self.contact)


class CarePlanItem(VModel):
    resident = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="care")
    need = models.CharField(_("need"), max_length=150)
    action = models.TextField(_("planned care"))
    frequency = models.CharField(_("frequency"), max_length=60)
    review_on = models.DateField(_("review on"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)


class MedicationOrder(VModel):
    resident = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="medications")
    medicine = models.CharField(_("medicine"), max_length=200)
    dose = models.CharField(_("dose"), max_length=100)
    times = models.CharField(_("times (e.g. 08:00,20:00)"), max_length=100)
    start_on = models.DateField(_("from"))
    end_on = models.DateField(_("until"), null=True, blank=True)
    prescriber = models.CharField(_("prescriber"), max_length=150, blank=True)


class Administration(VModel):
    """Medication administration record: each planned dose given, refused or missed, by whom."""
    order = models.ForeignKey(MedicationOrder, on_delete=models.PROTECT, related_name="administrations")
    planned_at = models.DateTimeField(_("planned at"))
    outcome = models.CharField(_("outcome"), max_length=8,
                               choices=[("given", _("Given")), ("refused", _("Refused")), ("missed", _("Missed"))])
    note = models.CharField(_("note"), max_length=255, blank=True)

    class Meta:
        ordering = ["-planned_at"]
        constraints = [models.UniqueConstraint(fields=["order", "planned_at"], name="nh_dose_once")]


class MonthlyBill(VModel):
    resident = models.ForeignKey(Resident, on_delete=models.PROTECT, related_name="bills")
    month = models.DateField(_("month"))
    amount = money("amount", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)

    class Meta:
        ordering = ["-month"]
        constraints = [models.UniqueConstraint(fields=["resident", "month"], name="nh_bill_once")]
