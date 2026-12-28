from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class LocalRuleSet(VModel):
    country = models.CharField(_("country"), max_length=2)
    association_type = models.ForeignKey("omni_associations.AssociationType", null=True, blank=True, on_delete=models.PROTECT)
    legal_reference = models.CharField(_("legal reference"), max_length=200)
    notice_days = models.PositiveIntegerField(_("notice days"), default=15)
    max_proxies = models.PositiveIntegerField(_("maximum proxies"), default=1)
    membership_currency = models.CharField(_("currency"), max_length=3, default="XAF")
    active = models.BooleanField(_("active"), default=True)
