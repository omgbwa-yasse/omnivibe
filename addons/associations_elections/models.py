from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class OnlineBallot(VModel):
    election = models.ForeignKey("omni_associations.Election", on_delete=models.CASCADE, related_name="+")
    starts_at = models.DateTimeField(_("opening"))
    ends_at = models.DateTimeField(_("closing"))
    secret = models.BooleanField(_("secret ballot"), default=True)
    two_factor = models.BooleanField(_("two-factor authentication"), default=True)
    status = models.CharField(_("status"), max_length=12, default="draft")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["election"], name="assoc_online_ballot_once")]
