"""Rules of the discipline add-on (RG01–RG05)."""

from __future__ import annotations

import datetime as dt

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import assign_number, require

from .models import Case, CommitteeMember, Hearing, Measure, Recusal

M = "church_discipline"


def validate_case(c: Case) -> None:
    require(c.reported_on <= timezone.localdate(), "RG01", _("The date is in the future."), "reported_on")
    require(not CommitteeMember.objects.filter(entity_id=c.entity_id, member_id=c.member_id).exists() or
            c.pk is not None, "RG02",
            _("A member of the committee concerned by a case must first leave the committee."), "member")
    assign_number(c, module=M, setting="numbering.case_pattern", name="case", on=c.reported_on)


def validate_hearing(h: Hearing) -> None:
    require(h.case.status in ("open", "hearing", "appealed"), "RG03", _("The case is no longer heard."))
    require(h.date <= timezone.localdate(), "RG03", _("The date is in the future."), "date")


def validate_recusal(r: Recusal) -> None:
    require(r.committee_member.entity_id == r.case.entity_id, "RG02", _("Not a member of this committee."))


def guard_decide(c: Case, actor, data) -> None:
    """RG03 no decision before the person concerned has been heard; RG04 a time-limited measure has an end."""
    require(c.hearings.filter(person_heard=True).exists(), "RG03",
            _("The person concerned must be heard before any decision."))
    me = CommitteeMember.objects.filter(entity_id=c.entity_id, member__contact__name=getattr(actor, "get_full_name",
                                                                                                lambda: "")()).first()
    if me:
        require(not c.recusals.filter(committee_member=me).exists(), "RG02", _("You have recused yourself."))
    measure = Measure.objects.filter(entity_id=c.entity_id, pk=data.get("measure_id")).first()
    require(measure is not None, "RG04", _("Choose the measure."), "measure_id")
    require(bool((data.get("decision") or "").strip()), "RG04", _("Write the decision and its reasons."), "decision")
    c.measure, c.decision, c.decided_on = measure, data["decision"].strip(), timezone.localdate()
    if measure.needs_end:
        require(bool(data.get("measure_end")), "RG04", _("Give the end of the measure."), "measure_end")
        c.measure_end = dt.date.fromisoformat(data["measure_end"])


def guard_appeal(c: Case, actor, data) -> None:
    """RG05 an appeal within P02 days of the decision."""
    days = int(get_setting(M, "appeal.days", entity=c.entity_id) or 30)
    require(c.decided_on and (timezone.localdate() - c.decided_on).days <= days, "RG05",
            _("The appeal period (%(n)s days) is over.") % {"n": days})


def guard_close(c: Case, actor, data) -> None:
    require(not c.steps.filter(done_on__isnull=True).exists(), "RG05",
            _("The restoration plan is not finished."))
