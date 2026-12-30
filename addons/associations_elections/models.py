from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel


class OnlineBallot(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("closed", "cancelled")
    election = models.ForeignKey("omni_associations.Election", on_delete=models.CASCADE, related_name="+")
    starts_at = models.DateTimeField(_("opening"))
    ends_at = models.DateTimeField(_("closing"))
    secret = models.BooleanField(_("secret ballot"), default=True)
    two_factor = models.BooleanField(_("two-factor authentication"), default=True)
    electors = models.PositiveIntegerField(_("members with voting right"), default=0, editable=False)
    turnout = models.PositiveIntegerField(_("votes cast"), default=0, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["election"], condition=~Q(status="cancelled"),
                                               name="assoc_online_ballot_once")]

    def __str__(self) -> str:
        return str(self.election)


class BallotChoice(VModel):
    """One line of the ballot paper, with its running count: a candidate, or a blank vote (no candidacy).

    The paper is written once, when the ballot opens. Only the counter moves afterwards: nothing here says who
    voted or when, so a secret vote cannot be traced back. The counts are published at closing time only."""

    ballot = models.ForeignKey(OnlineBallot, on_delete=models.CASCADE, related_name="paper")
    office = models.ForeignKey("omni_associations.Office", on_delete=models.PROTECT, related_name="+")
    candidacy = models.ForeignKey("omni_associations.Candidacy", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+")
    votes = models.PositiveIntegerField(_("votes"), default=0, editable=False)

    class Meta:
        ordering = ["ballot", "office", "pk"]


class BallotVoter(VModel):
    """Signed voters' list: a member votes once. The choice is kept only when the ballot is not secret."""

    ballot = models.ForeignKey(OnlineBallot, on_delete=models.CASCADE, related_name="voters")
    member = models.ForeignKey("omni_associations.Member", on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("member"))
    voted_at = models.DateTimeField(_("voted at"))
    choices = models.JSONField(_("choices"), default=dict, blank=True, editable=False)
    detail = models.TextField(_("vote (open ballot, shown after closing)"), blank=True, editable=False)

    class Meta:
        ordering = ["ballot", "voted_at"]
        constraints = [models.UniqueConstraint(fields=["ballot", "member"], name="assoc_ballot_voter_once")]
