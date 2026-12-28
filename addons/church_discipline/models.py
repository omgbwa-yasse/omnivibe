"""Discipline add-on of Church (145), from ChurchWave (discipline): committee, cases with confidential facts,
hearing (right to be heard), recusal, decision and measure, appeal, restoration plan. Strictly restricted access."""

from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


class Measure(VReference):
    """Warning, suspension from ministry, suspension from communion, exclusion…"""

    needs_end = models.BooleanField(_("limited in time"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("discipline_measure")]


class CommitteeMember(VModel):
    member = models.ForeignKey("omni_church.Member", on_delete=models.PROTECT, related_name="+")
    role = models.CharField(_("role"), max_length=60, default="Membre")
    since = models.DateField(_("since"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["member"], name="discipline_committee_once")]


class Case(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Opened")
        HEARING = "hearing", _("Hearing")
        DECIDED = "decided", _("Decided")
        APPEALED = "appealed", _("Appealed")
        RESTORING = "restoring", _("Restoration in progress")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    member = models.ForeignKey("omni_church.Member", on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("person concerned"))
    reported_on = models.DateField(_("reported on"))
    facts = models.TextField(_("facts (confidential)"))
    measure = models.ForeignKey(Measure, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                editable=False)
    decision = models.TextField(_("decision and reasons"), blank=True, editable=False)
    decided_on = models.DateField(_("decided on"), null=True, blank=True, editable=False)
    measure_end = models.DateField(_("measure until"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-reported_on"]


class Recusal(VModel):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="recusals")
    committee_member = models.ForeignKey(CommitteeMember, on_delete=models.PROTECT, related_name="+")
    reason = models.CharField(_("reason"), max_length=200)


class Hearing(VModel):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="hearings")
    date = models.DateField(_("date"))
    person_heard = models.BooleanField(_("the person concerned was heard"), default=True)
    attendees = models.CharField(_("committee present"), max_length=255)
    notes = models.TextField(_("notes (confidential)"))

    class Meta:
        ordering = ["date"]


class RestorationStep(VModel):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField(_("order"), default=1)
    action = models.CharField(_("step"), max_length=200)
    due_on = models.DateField(_("due on"))
    done_on = models.DateField(_("done on"), null=True, blank=True)

    class Meta:
        ordering = ["case", "order"]
