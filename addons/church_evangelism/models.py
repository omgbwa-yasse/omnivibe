"""Evangelism add-on of Church (145), from ChurchWave (evangelism): campaigns, zones, field teams, outings and
the people met, who become visitors of the church (and start the integration path)."""

from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, unique_code


class Campaign(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        RUNNING = "running", _("Running")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    goal_contacts = models.PositiveIntegerField(_("goal: people met"), default=0)
    theme = models.CharField(_("theme"), max_length=200, blank=True)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PLANNED,
                              editable=False)

    class Meta:
        ordering = ["-start"]
        constraints = [unique_code("evangelism_campaign")]

    def __str__(self) -> str:
        return self.name


class Zone(VModel):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="zones")
    name = models.CharField(_("zone"), max_length=120)
    area = models.CharField(_("neighbourhoods / landmarks"), max_length=255, blank=True)

    def __str__(self) -> str:
        return self.name


class Team(VModel):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="teams")
    name = models.CharField(_("team"), max_length=120)
    leader = models.ForeignKey("omni_church.Member", on_delete=models.PROTECT, related_name="+")

    def __str__(self) -> str:
        return self.name


class TeamMember(VModel):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    member = models.ForeignKey("omni_church.Member", on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["team", "member"], name="evangelism_team_member_once")]


class Outing(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    team = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="outings")
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="outings")
    date = models.DateField(_("date"))
    hours = models.DecimalField(_("hours"), max_digits=4, decimal_places=1, default=2)
    tracts = models.PositiveIntegerField(_("tracts / bibles given"), default=0)
    report = models.TextField(_("report"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED,
                              editable=False)

    class Meta:
        ordering = ["-date"]


class FieldContact(VModel):
    class Interest(models.TextChoices):
        PRAYER = "prayer", _("Prayer")
        VISIT = "visit", _("Wants a visit")
        STUDY = "study", _("Bible study")
        DECISION = "decision", _("Gave his life to Christ")
        NONE = "none", _("Just met")

    class Status(models.TextChoices):
        NEW = "new", _("To follow up")
        FOLLOWED = "followed", _("Followed up")
        VISITOR = "visitor", _("Came to church")
        LOST = "lost", _("Not reachable")

    FINAL = ("visitor", "lost")
    outing = models.ForeignKey(Outing, on_delete=models.PROTECT, related_name="contacts")
    name = models.CharField(_("name"), max_length=150)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    area = models.CharField(_("neighbourhood"), max_length=120, blank=True)
    interest = models.CharField(_("interest"), max_length=10, choices=Interest.choices, default=Interest.NONE)
    consent = models.BooleanField(_("agrees to be contacted"), default=False)
    notes = models.TextField(_("notes"), blank=True)
    member_ref = models.CharField(_("visitor record"), max_length=40, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.NEW, editable=False)
