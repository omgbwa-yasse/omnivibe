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


class MissionApplication(VModel):
    """A member offers to take part in a mission; a manager accepts or declines."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    mission = models.ForeignKey(VolunteerMission, on_delete=models.CASCADE, related_name="applications")
    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("member"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["mission", "created_at"]
        constraints = [models.UniqueConstraint(fields=["mission", "member"], name="assoc_mission_application_once")]
