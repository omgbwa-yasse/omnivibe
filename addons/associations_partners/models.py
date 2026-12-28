from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel, money


class Partner(VModel):
    association = models.ForeignKey("omni_associations.Association", on_delete=models.CASCADE, related_name="+")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=30, default="sponsor")
    commitment = models.TextField(_("commitment"), blank=True)
    contribution = money("contribution")
    active = models.BooleanField(_("active"), default=True)
