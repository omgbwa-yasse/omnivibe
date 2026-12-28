from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class Commission(VModel):
    association = models.ForeignKey("omni_associations.Association", on_delete=models.CASCADE, related_name="+")
    section = models.ForeignKey("omni_associations.Section", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    name = models.CharField(_("name"), max_length=180)
    mandate = models.TextField(_("mandate"), blank=True)
    starts_on = models.DateField(_("start"))
    ends_on = models.DateField(_("end"), null=True, blank=True)
    active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]


class CommissionMember(VModel):
    commission = models.ForeignKey(Commission, on_delete=models.CASCADE, related_name="members")
    member = models.ForeignKey("omni_associations.Member", on_delete=models.PROTECT, related_name="+")
    role = models.CharField(_("role"), max_length=120, default="Membre")
    active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["commission", "role"]
        constraints = [models.UniqueConstraint(fields=["commission", "member"], name="assoc_commission_member_once")]
