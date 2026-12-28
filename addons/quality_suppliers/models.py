"""Supplier quality: approval status, non-conformities charged to the supplier, periodic evaluations, audits."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Supplier(SectorModel):
    class State(models.TextChoices):
        PENDING = "pending", _("To be approved")
        APPROVED = "approved", _("Approved")
        CONDITIONAL = "conditional", _("Under watch")
        BLOCKED = "blocked", _("Blocked")

    name = models.CharField(_("name"), max_length=200)
    contact = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+", verbose_name=_("contact"))
    scope = models.CharField(_("products or services"), max_length=300, blank=True)
    critical = models.BooleanField(_("critical supplier"), default=False)
    state = models.CharField(_("state"), max_length=12, choices=State.choices, default=State.PENDING)
    last_grade = models.CharField(_("last grade"), max_length=1, blank=True, editable=False)

    class Meta:
        ordering = ["name"]


class Incident(SectorModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="incidents")
    nonconformity = models.OneToOneField("omni_quality.NonConformity", on_delete=models.CASCADE, related_name="+",
                                         verbose_name=_("non-conformity"))

    class Meta:
        ordering = ["-id"]


class Evaluation(SectorModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="evaluations")
    period_start = models.DateField(_("from"))
    period_end = models.DateField(_("to"))
    delivery = models.DecimalField(_("delivery (0-10)"), max_digits=4, decimal_places=1)
    price = models.DecimalField(_("price (0-10)"), max_digits=4, decimal_places=1)
    service = models.DecimalField(_("service (0-10)"), max_digits=4, decimal_places=1)
    quality = models.DecimalField(_("quality (0-10)"), max_digits=4, decimal_places=1, default=0, editable=False)
    score = models.DecimalField(_("score /10"), max_digits=4, decimal_places=1, default=0, editable=False)
    grade = models.CharField(_("grade"), max_length=1, blank=True, editable=False)
    nc_count = models.PositiveIntegerField(_("non-conformities in the period"), default=0, editable=False)

    class Meta:
        ordering = ["-period_end"]


class Audit(SectorModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="audits")
    date = models.DateField(_("date"))
    auditor = models.CharField(_("auditor"), max_length=200)
    result = models.CharField(_("result"), max_length=12, choices=[("ok", _("Compliant")),
                                                                  ("reserves", _("With reservations")),
                                                                  ("ko", _("Not compliant"))])
    findings = models.TextField(_("findings"), blank=True)

    class Meta:
        ordering = ["-date"]
