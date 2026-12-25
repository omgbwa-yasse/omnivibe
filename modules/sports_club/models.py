"""Module 110 Club sportif / fédération: seasons, age categories, licences (members of 79 Adhésions),
teams and rosters, competitions, matches and results, standings."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Season(SectorModel):
    name = models.CharField(_("name"), max_length=20)
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"))


class AgeCategory(SectorModel):
    code = models.SlugField(_("code"), max_length=10, help_text="U13, U17, Seniors…")
    name = models.CharField(_("name"), max_length=40)
    min_age = models.PositiveIntegerField(_("minimum age"), default=0)
    max_age = models.PositiveIntegerField(_("maximum age"), default=99)


class Licence(SectorModel):
    member = models.ForeignKey("omni_memberships.Member", on_delete=models.PROTECT, related_name="+")
    season = models.ForeignKey(Season, on_delete=models.PROTECT, related_name="licences")
    category = models.ForeignKey(AgeCategory, on_delete=models.PROTECT, related_name="licences")
    number = models.CharField(_("licence number"), max_length=40, blank=True)
    medical_certificate_date = models.DateField(_("medical certificate"), null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["member", "season"], name="club_licence_uniq")]


class Team(SectorModel):
    name = models.CharField(_("name"), max_length=80)
    season = models.ForeignKey(Season, on_delete=models.PROTECT, related_name="teams")
    category = models.ForeignKey(AgeCategory, on_delete=models.PROTECT, related_name="teams")
    coach = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+")
    players = models.ManyToManyField(Licence, blank=True, related_name="teams")
    external = models.BooleanField(_("opponent club"), default=False)


class Competition(SectorModel):
    name = models.CharField(_("name"), max_length=120)
    season = models.ForeignKey(Season, on_delete=models.PROTECT, related_name="competitions")
    teams = models.ManyToManyField(Team, blank=True, related_name="competitions")


class Match(SectorModel):
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name="matches")
    home = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="+")
    away = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="+")
    kickoff = models.DateTimeField(_("kick-off"))
    venue = models.CharField(_("venue"), max_length=120, blank=True)
    home_score = models.PositiveIntegerField(_("home score"), null=True, blank=True)
    away_score = models.PositiveIntegerField(_("away score"), null=True, blank=True)
    state = models.CharField(_("state"), max_length=10, default="scheduled",
                             choices=[("scheduled", _("Scheduled")), ("played", _("Played")),
                                      ("postponed", _("Postponed"))])
    LOCKED = ("home_score", "away_score")
