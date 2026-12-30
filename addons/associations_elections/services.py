"""Online ballot: opened on a frozen list of candidates, one vote per member, counted at closing."""
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.associations.models import Candidacy
from modules.associations.services import voters
from omni.core import audit, two_factor

from .models import BallotChoice, BallotVoter, OnlineBallot


def _require(condition, message: str, field: str = "__all__") -> None:
    if not condition:
        raise ValidationError({field: [message]})


def validate_ballot(ballot) -> None:
    _require(ballot.ends_at > ballot.starts_at, _("The ballot must close after it opens."), "ends_at")
    if ballot.pk:
        _require(OnlineBallot.objects.get(pk=ballot.pk).status == "draft",
                 _("An open ballot can no longer be changed."))


def electorate(ballot) -> list:
    """Members entitled to vote: those of the meeting that holds the election, otherwise every member with a
    voting category (of the section, for a section body), up to date with the dues when the setting asks for it."""
    election = ballot.election
    if election.meeting_id:
        return voters(election.meeting)
    organ = SimpleNamespace(kind="assembly", section_id=election.organ.section_id, section=election.organ.section)
    return voters(SimpleNamespace(association_id=election.association_id, entity_id=election.entity_id, organ=organ,
                                  starts_at=timezone.localtime()))


# ── Life of the ballot (workflows.py) ────────────────────────────────────────────────────────
def guard_open(ballot, actor, data) -> None:
    _require(ballot.election.status == "voting", _("Open the vote on the election first."))
    _require(ballot.ends_at > timezone.now(), _("The closing date has passed."), "ends_at")
    candidacies = list(ballot.election.candidacies.filter(archived_at__isnull=True))
    _require(candidacies, _("No candidacy."))
    _require(not any(c.votes for c in candidacies),
             _("Votes were already entered by hand on the candidacies: reset them to zero first."))
    _require(electorate(ballot), _("No member has the right to vote."))


def effect_open(ballot, actor, data) -> None:
    """Write the ballot paper: from now on the candidates no longer change."""
    ballot.electors = len(electorate(ballot))
    candidacies = list(ballot.election.candidacies.filter(archived_at__isnull=True).order_by("office", "pk"))
    lines = [(c.office_id, c.pk) for c in candidacies] + [(o, None) for o in {c.office_id for c in candidacies}]
    BallotChoice.objects.bulk_create(
        BallotChoice(entity_id=ballot.entity_id, ballot=ballot, office_id=office, candidacy_id=candidacy)
        for office, candidacy in lines)


def guard_close(ballot, actor, data) -> None:
    everyone = ballot.voters.count() >= len(electorate(ballot))
    _require(timezone.now() >= ballot.ends_at or everyone,
             _("The ballot can be closed once the closing date has passed or every member has voted."))


def effect_close(ballot, actor, data) -> None:
    """Report the count on the candidacies, where the results are proclaimed."""
    ballot.turnout = ballot.voters.count()
    lines = list(ballot.paper.select_related("office", "candidacy__member__contact"))
    for line in lines:
        if line.candidacy_id:
            Candidacy.objects.filter(pk=line.candidacy_id).update(votes=line.votes)
    if not ballot.secret:
        names = {line.pk: f"{line.office.name} : {line.candidacy.member.contact.name if line.candidacy_id else '—'}"
                 for line in lines}
        for voter in ballot.voters.all():
            voter.detail = "\n".join(names[pk] for pk in voter.choices.values() if pk in names)
            voter.save(update_fields=["detail"])


def check_proclaim(election) -> None:
    _require(not OnlineBallot.objects.filter(election=election, status="open").exists(),
             _("Close the online ballot before proclaiming the results."))


# ── Vote of a member ─────────────────────────────────────────────────────────────────────────
def is_running(ballot) -> bool:
    return (ballot.status == "open" and ballot.archived_at is None and ballot.election.status == "voting"
            and ballot.starts_at <= timezone.now() < ballot.ends_at)


def vote(*, ballot_id: int, member, user, choices, code: str = "") -> BallotVoter:
    """Record the vote of `member`: `choices` gives one line of the paper per office ({office id: line id})."""
    with transaction.atomic():
        ballot = OnlineBallot.objects.select_for_update().select_related("election__organ").filter(
            pk=ballot_id, election__association_id=member.association_id).first()
        _require(ballot is not None and is_running(ballot), _("This ballot is not open."))
        _require(member.pk in {m.pk for m in electorate(ballot)}, _("You do not have the right to vote in this ballot."))
        already = _("You have already voted.")
        _require(not ballot.voters.filter(member=member).exists(), already)
        paper: dict[str, set[int]] = {}
        for office, line in ballot.paper.values_list("office_id", "pk"):
            paper.setdefault(str(office), set()).add(line)
        try:
            picked = {str(office): int(line) for office, line in dict(choices or {}).items()}
        except (TypeError, ValueError):
            picked = {}
        _require(paper and set(picked) == set(paper) and all(picked[o] in paper[o] for o in paper),
                 _("Choose a candidate or a blank vote for each office."), "choices")
        if ballot.two_factor:
            _require(two_factor.is_enabled(user),
                     _("This ballot requires two-factor authentication: switch it on in the security of your account."),
                     "two_factor")
    # Outside the transaction: a wrong code must stay counted, not be rolled back with the refused vote.
    if ballot.two_factor:
        _require(two_factor.check(user=user, code=str(code or "").strip()), _("The code is incorrect."), "code")
    try:
        with transaction.atomic():
            ballot = OnlineBallot.objects.select_for_update().select_related("election").get(pk=ballot.pk)
            _require(is_running(ballot), _("This ballot is not open."))
            voter = BallotVoter.objects.create(entity_id=ballot.entity_id, ballot=ballot, member=member,
                                               voted_at=timezone.now(), choices={} if ballot.secret else picked)
            BallotChoice.objects.filter(ballot=ballot, pk__in=picked.values()).update(votes=F("votes") + 1)
            audit.log(actor=user, action="vote", obj=voter)
    except IntegrityError:
        raise ValidationError(already) from None
    return voter


def describe(ballot, member) -> dict:
    """The ballot as the member sees it; the counts appear only once the results are proclaimed."""
    election = ballot.election
    proclaimed = election.status == "proclaimed"
    upcoming = (ballot.status == "draft" or ballot.starts_at > timezone.now()) and election.status in ("open", "voting")
    offices: dict[int, dict] = {}
    lines = ballot.paper.select_related("office", "candidacy__member__contact").order_by("office__order", "pk")
    if not lines and proclaimed:                                  # voted without this ballot: official results only
        lines = [SimpleNamespace(pk=None, office=c.office, candidacy=c, candidacy_id=c.pk)
                 for c in election.candidacies.select_related("office", "member__contact")]
    for line in lines:
        row = offices.setdefault(line.office.pk, {"id": line.office.pk, "name": line.office.name, "choices": []})
        c = line.candidacy
        if c is None and proclaimed:
            continue
        row["choices"].append({
            "id": line.pk, "candidate": c.member.contact.name if c else None,
            **({"votes": c.votes, "elected": c.elected} if c and proclaimed else {})})
    running = is_running(ballot)
    voted = ballot.voters.filter(member=member).exists()
    return {
        "id": ballot.pk, "title": election.title, "starts_at": ballot.starts_at.isoformat(),
        "ends_at": ballot.ends_at.isoformat(), "status": ballot.status, "election_status": election.status,
        "phase": "open" if running else "upcoming" if upcoming else "closed", "secret": ballot.secret,
        "two_factor": ballot.two_factor, "offices": list(offices.values()), "voted": voted,
        "can_vote": running and not voted and member.pk in {m.pk for m in electorate(ballot)},
    }
