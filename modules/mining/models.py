"""Mines and quarries (module 85): mining titles, sites, materials with royalty rates, explosives magazine
register (receipts, issues, returns, reconciliation per blast), blasts, daily production, stockpiles,
weighbridge tickets and sales (module 17), royalties and rehabilitation provision, environmental readings.
Equipment upkeep is 35 Maintenance; health and safety incidents are the OHS module."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

T = dict(max_digits=14, decimal_places=3, default=0)


class Title(VModel):
    """Titre minier / autorisation d'exploitation de carrière."""
    number = models.CharField(max_length=60)
    kind = models.CharField(max_length=12, choices=[("quarry", _("Quarry authorisation")),
                                                    ("small_mine", _("Small-scale mining permit")),
                                                    ("mine", _("Mining permit"))])
    holder = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    area_ha = models.DecimalField(max_digits=12, decimal_places=4)
    valid_from = models.DateField()
    valid_to = models.DateField()
    annual_cap_t = models.DecimalField(_("authorised annual tonnage"), max_digits=14, decimal_places=3, null=True,
                                       blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="min_title_no")]


class Site(VModel):
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=120)
    title = models.ForeignKey(Title, on_delete=models.PROTECT, related_name="sites")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="min_site_code")]


class Material(VReference):
    """Product sold: gravel 5/15, sand, laterite, gold (g), cassiterite…"""
    unit = models.CharField(max_length=6, default="t")
    royalty_rate = models.DecimalField(_("ad valorem royalty %"), max_digits=6, decimal_places=3, default=0)
    royalty_per_unit = money("royalty per unit")
    price = money("list price per unit")

    class Meta(VReference.Meta):
        constraints = [unique_code("min_material")]


class Explosive(VReference):
    unit = models.CharField(max_length=6, default="kg", help_text=_("kg, detonators (u), metres of cord"))

    class Meta(VReference.Meta):
        constraints = [unique_code("min_explosive")]


class MagazineEntry(VModel):
    """Explosives register (registre des explosifs): every receipt, issue, return, destruction."""
    explosive = models.ForeignKey(Explosive, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField()
    kind = models.CharField(max_length=10, choices=[("receipt", _("Receipt")), ("issue", _("Issue to blaster")),
                                                    ("return", _("Return unused")), ("destroyed", _("Destroyed"))])
    quantity = models.DecimalField(**T)
    blast = models.ForeignKey("Blast", null=True, blank=True, on_delete=models.PROTECT, related_name="magazine")
    reference = models.CharField(_("delivery note / permit"), max_length=80, blank=True)
    blaster = models.CharField(_("shot-firer (licence no.)"), max_length=120, blank=True)


class Blast(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        FIRED = "fired", _("Fired")
        RECONCILED = "reconciled", _("Reconciled")

    FINAL = ("reconciled",)
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="blasts")
    planned_at = models.DateTimeField()
    holes = models.PositiveSmallIntegerField(default=0)
    expected_t = models.DecimalField(**T)
    blaster = models.CharField(max_length=120)
    misfires = models.PositiveSmallIntegerField(default=0, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Production(VModel):
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="productions")
    date = models.DateField()
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(**T)
    grade = models.CharField(_("grade / content"), max_length=40, blank=True)
    shift = models.CharField(max_length=10, blank=True)


class Ticket(VModel):
    """Weighbridge ticket: one truck leaving with a material."""
    number = models.CharField(max_length=30, blank=True, editable=False)
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="tickets")
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="+")
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    truck = models.CharField(_("truck plate"), max_length=20)
    axles = models.PositiveSmallIntegerField(default=3)
    gross_t = models.DecimalField(max_digits=8, decimal_places=3)
    tare_t = models.DecimalField(max_digits=8, decimal_places=3)
    net_t = models.DecimalField(max_digits=8, decimal_places=3, default=0, editable=False)
    unit_price = money("unit price", editable=False)
    amount = money("amount", editable=False)
    royalty = money("royalty", editable=False)
    invoice_number = models.CharField(max_length=40, blank=True, editable=False)
    at = models.DateTimeField(editable=False, null=True)


class EnvReading(VModel):
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="readings")
    at = models.DateTimeField()
    parameter = models.CharField(max_length=10, choices=[("dust", _("Dust PM10 µg/m³")), ("noise", _("Noise dB(A)")),
                                                         ("vibration", _("Vibration mm/s")),
                                                         ("turbidity", _("Water turbidity NTU"))])
    value = models.DecimalField(max_digits=10, decimal_places=3)
    exceeds = models.BooleanField(default=False, editable=False)
