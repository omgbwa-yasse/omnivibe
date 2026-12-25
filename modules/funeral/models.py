"""Module 114 Pompes funèbres: deceased files, family contact, catalogue of services (coffin, transport,
mortuary care, morgue days…), ceremonies in rooms or places, pre-need plans (76 Contrats)."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money, qty


class DeceasedFile(SectorModel):
    class State(models.TextChoices):
        OPEN = "open", _("Open")
        INVOICED = "invoiced", _("Invoiced")
        CLOSED = "closed", _("Closed")

    number = models.CharField(_("number"), max_length=40, blank=True)
    deceased_name = models.CharField(_("deceased"), max_length=200)
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    death_date = models.DateField(_("date of death"))
    death_place = models.CharField(_("place of death"), max_length=200, blank=True)
    death_certificate_ref = models.CharField(_("death certificate"), max_length=60, blank=True)
    family_contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    pre_need_contract = models.ForeignKey("omni_contracts.Contract", null=True, blank=True, on_delete=models.PROTECT,
                                          related_name="+")
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")


class FileService(SectorModel):
    file = models.ForeignKey(DeceasedFile, on_delete=models.CASCADE, related_name="services")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = qty(_("quantity"), default=Decimal("1"))
    unit_price = money(_("unit price"))


class CeremonyPlace(SectorModel):
    name = models.CharField(_("name"), max_length=120, help_text="Salon funéraire, chapelle…")
    capacity = models.PositiveIntegerField(_("capacity"), default=50)


class Ceremony(SectorModel):
    file = models.ForeignKey(DeceasedFile, on_delete=models.CASCADE, related_name="ceremonies")
    kind = models.CharField(_("kind"), max_length=12,
                            choices=[("viewing", _("Viewing / wake")), ("religious", _("Religious service")),
                                     ("burial", _("Burial")), ("cremation", _("Cremation")),
                                     ("transfer", _("Body transfer"))])
    place = models.ForeignKey(CeremonyPlace, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    external_place = models.CharField(_("external place"), max_length=200, blank=True)
    start = models.DateTimeField(_("start"))
    end = models.DateTimeField(_("end"))
    officiant = models.CharField(_("officiant"), max_length=120, blank=True)
