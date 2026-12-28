from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel, money


class FundingCampaign(VModel):
    association = models.ForeignKey("omni_associations.Association", on_delete=models.CASCADE, related_name="+")
    title = models.CharField(_("title"), max_length=200)
    goal = money("goal")
    collected = money("collected", editable=False)
    currency = models.CharField(_("currency"), max_length=3, default="XAF")
    starts_on = models.DateField(_("start"))
    ends_on = models.DateField(_("end"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, default="planned")


class Donation(VModel):
    campaign = models.ForeignKey(FundingCampaign, on_delete=models.CASCADE, related_name="donations")
    donor_name = models.CharField(_("donor"), max_length=180)
    donor_contact = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    amount = money("amount")
    currency = models.CharField(_("currency"), max_length=3, default="XAF")
    donated_on = models.DateField(_("date"))
    method = models.CharField(_("method"), max_length=20, default="cash")
    status = models.CharField(_("status"), max_length=10, default="recorded")
    receipt_number = models.CharField(_("receipt"), max_length=40, blank=True)
