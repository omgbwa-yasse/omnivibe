from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class Volunteer(VModel):
    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+")
    skills = models.JSONField(_("skills"), default=list, blank=True)
    availability = models.CharField(_("availability"), max_length=200, blank=True)
    active = models.BooleanField(_("active"), default=True)


class VolunteerMission(VModel):
    association = models.ForeignKey("omni_associations.Association", on_delete=models.CASCADE, related_name="+")
    title = models.CharField(_("title"), max_length=200)
    place = models.CharField(_("place"), max_length=200, blank=True)
    starts_on = models.DateField(_("start"))
    ends_on = models.DateField(_("end"), null=True, blank=True)
    seats = models.PositiveIntegerField(_("seats"), default=0)
    status = models.CharField(_("status"), max_length=10, default="open")
