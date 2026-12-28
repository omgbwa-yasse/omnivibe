"""Rules of module 146 (RG01–RG18): legal status, members per kind of association, dues and arrears, general
assemblies (notice, quorum, proxies, majorities), elections and mandates, solidarity fund, activities and cash
book, remittance to the parent section, legal filings, political investitures, reports."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.apps import apps
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import add_months, assign_number, require

from .models import (
    Activity,
    Association,
    Candidacy,
    CashEntry,
    DuesCall,
    DuesLine,
    DuesScale,
    Election,
    Investiture,
    Mandate,
    Meeting,
    MeetingAttendance,
    Member,
    MemberTransfer,
    Payment,
    Remittance,
    Resolution,
    Section,
    SolidarityRequest,
    Statute,
    TontineLink,
)

M = "associations"
ZERO = Decimal("0")
LEFT = Member.FINAL


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _today():
    return timezone.localdate()


# ── RG01 association and statutes ────────────────────────────────────────────────────────────
def validate_association(a: Association) -> None:
    require(not a.declared_on or a.declared_on <= _today(), "RG01", _("The date is in the future."), "declared_on")
    if a.type_id and a.type.is_party:
        require(a.legal_form == "party", "RG01", _("A political party has the legal form « political party »."),
                "legal_form")


def guard_activate(a: Association, actor, data) -> None:
    """RG01 a declared association is active only with its declaration receipt (law 90/053, 90/056)."""
    if a.legal_form != "de_facto":
        require(bool(a.receipt_number and a.declared_on), "RG01",
                _("Give the declaration receipt number and date first."))


def guard_adopt_statute(st: Statute, actor, data) -> None:
    """RG01 one version in force per kind: the previous one is superseded."""
    require(bool(st.text.strip()), "RG01", _("The text is empty."))
    Statute.objects.filter(association=st.association, kind=st.kind, status="in_force").exclude(pk=st.pk).update(
        status="superseded"
    )
    st.adopted_on = _today()


# ── RG02–RG04 members ────────────────────────────────────────────────────────────────────────
def validate_section(sec: Section) -> None:
    if sec.parent_id:
        require(sec.parent.association_id == sec.association_id, "RG02",
                _("The parent section belongs to another association."), "parent")
        node, seen = sec.parent, {sec.pk}
        while node is not None:
            require(node.pk not in seen, "RG02", _("A section cannot be its own parent."), "parent")
            seen.add(node.pk)
            node = node.parent
    require(ZERO <= sec.remittance_rate <= 100, "RG15", _("The rate is between 0 and 100."), "remittance_rate")


def validate_member(m: Member) -> None:
    """RG02 fields required by the kind of association; company members only where allowed; sponsor and section
    of the same association."""
    t = m.association.type
    require(m.applied_on <= _today(), "RG02", _("The date is in the future."), "applied_on")
    if m.contact.kind == "company":
        require(t.companies_allowed, "RG02", _("This association only admits individuals."), "contact")
    checks = [
        (t.needs_profession, "profession", _("Give the profession.")),
        (t.needs_profession, "order_number", _("Give the order or licence number.")),
        (t.needs_area, "area", _("Give the neighbourhood.")),
        (t.needs_origin, "origin_village", _("Give the village of origin.")),
        (t.needs_country, "country", _("Give the country of residence.")),
    ]
    for needed, field, msg in checks:
        if needed:
            require(bool(getattr(m, field).strip()), "RG02", msg, field)
    if m.section_id:
        require(m.section.association_id == m.association_id, "RG02",
                _("The section belongs to another association."), "section")
    if m.sponsor_id:
        require(m.sponsor.association_id == m.association_id and m.sponsor.status == "active", "RG02",
                _("The sponsor must be an active member of the association."), "sponsor")
        require(m.sponsor_id != m.pk, "RG02", _("A member cannot sponsor himself."), "sponsor")
    if _p("membership.require_sponsor", m.entity_id) and not m.pk:
        require(m.sponsor_id is not None, "RG02", _("A sponsor is required."), "sponsor")


def guard_admit(m: Member, actor, data) -> None:
    """RG03 admission: number, admission date, membership card valid P09 months."""
    assign_number(m, module=M, setting="numbering.member_pattern", name="member")
    m.admitted_on = _today()
    m.card_valid_until = add_months(m.admitted_on, int(_p("card.validity_months", m.entity_id) or 12))


def renew_card(m: Member, actor=None, data=None) -> dict:
    """RG03 renew the card for P09 months — only for a member up to date with his dues."""
    require(m.status == "active", "RG03", _("Only an active member has a card."))
    require(is_up_to_date(m), "RG07", _("The member has unpaid dues."))
    start = max(m.card_valid_until or _today(), _today())
    Member.objects.filter(pk=m.pk).update(
        card_valid_until=add_months(start, int(_p("card.validity_months", m.entity_id) or 12))
    )
    return {"card_valid_until": Member.objects.get(pk=m.pk).card_valid_until.isoformat()}


def transfer(m: Member, actor, data) -> dict:
    """RG04 move a member to another section of the same association (history kept)."""
    require(m.status not in LEFT, "RG04", _("This person is no longer a member."))
    to = Section.objects.filter(pk=data.get("section_id"), association_id=m.association_id).first()
    require(to is not None, "RG04", _("Choose a section of the association."), "section_id")
    require(to.pk != m.section_id, "RG04", _("The member is already in this section."), "section_id")
    MemberTransfer.objects.create(entity_id=m.entity_id, member=m, from_section_id=m.section_id, to_section=to,
                                  date=_today(), reason=data.get("reason", ""), created_by=actor)
    Member.objects.filter(pk=m.pk).update(section=to)
    return {"section": to.name}


def membership_card(m: Member, actor=None, data=None) -> dict:
    """R01 data of the membership card (printed by the member cards add-on or the document templates)."""
    require(m.status == "active", "RG03", _("Only an active member has a card."))
    return {
        "association": m.association.name,
        "acronym": m.association.acronym,
        "number": m.number,
        "holder": str(m.contact),
        "category": m.category.name,
        "section": m.section.name if m.section_id else "",
        "valid_until": m.card_valid_until.isoformat() if m.card_valid_until else None,
        "up_to_date": is_up_to_date(m),
        "offices": [f"{x.office.name} — {x.organ.name}" for x in current_mandates(m)],
    }


def current_mandates(m: Member):
    today = _today()
    return (m.mandates.filter(ended_on__isnull=True).filter(Q(end__isnull=True) | Q(end__gte=today))
            .select_related("office", "organ"))


# ── RG05–RG08 dues ───────────────────────────────────────────────────────────────────────────
def validate_scale(sc: DuesScale) -> None:
    require(sc.amount >= ZERO, "RG05", _("The amount cannot be negative."), "amount")
    if sc.section_id:
        require(sc.section.association_id == sc.association_id, "RG05",
                _("The section belongs to another association."), "section")


def scale_for(member: Member, period: str, on: dt.date) -> DuesScale | None:
    """RG05 the most specific scale in force: the member's section first, then the whole association."""
    qs = DuesScale.objects.filter(association_id=member.association_id, category_id=member.category_id,
                                  period=period, valid_from__lte=on, archived_at__isnull=True)
    return (qs.filter(section_id=member.section_id).order_by("-valid_from").first() if member.section_id else None) \
        or qs.filter(section__isnull=True).order_by("-valid_from").first()


def _section_tree(section: Section) -> list[int]:
    ids, todo = [], [section.pk]
    while todo:
        ids += todo
        todo = list(Section.objects.filter(parent_id__in=todo).values_list("pk", flat=True))
    return ids


def guard_issue_call(call: DuesCall, actor, data) -> None:
    """RG06 issuing a call creates one line per active member who pays dues (section and its sub-sections)."""
    members = Member.objects.filter(association_id=call.association_id, status="active",
                                    category__pays_dues=True).select_related("category")
    if call.section_id:
        members = members.filter(section_id__in=_section_tree(call.section))
    total = ZERO
    for m in members:
        sc = scale_for(m, call.period, call.period_start)
        if sc is None or sc.amount == ZERO:
            continue
        _line, made = DuesLine.objects.get_or_create(
            call=call, member=m, defaults={"entity_id": call.entity_id, "amount": sc.amount,
                                           "due_date": call.due_date})
        total += sc.amount if made else ZERO
    require(total > ZERO or call.lines.exists(), "RG06", _("No member owes this call (check the scales)."))
    call.expected = call.lines.aggregate(s=Sum("amount"))["s"] or ZERO


def is_up_to_date(m: Member, on: dt.date | None = None) -> bool:
    """RG07 up to date = no line still due after the grace period (P03)."""
    limit = (on or _today()) - dt.timedelta(days=int(_p("dues.grace_days", m.entity_id) or 0))
    return not DuesLine.objects.filter(member=m, status="open", due_date__lt=limit).exists()


def arrears(m: Member, actor=None, data=None) -> dict:
    lines = DuesLine.objects.filter(member=m, status="open").select_related("call")
    return {
        "member": str(m.contact),
        "up_to_date": is_up_to_date(m),
        "lines": [{"call": ln.call.label, "due_date": ln.due_date.isoformat(), "balance": str(ln.balance)}
                  for ln in lines],
        "total": str(sum((ln.balance for ln in lines), ZERO)),
    }


def validate_payment(p: Payment) -> None:
    """RG08 positive, not in the future, member of the association, line of this member and not overpaid;
    a recorded payment is frozen (cancel it instead)."""
    require(p.amount > ZERO, "RG08", _("The amount must be positive."), "amount")
    require(p.date <= _today(), "RG08", _("The date is in the future."), "date")
    require(p.member_id or p.payer.strip(), "RG08", _("Give the payer."), "payer")
    if p.member_id:
        require(p.member.association_id == p.association_id, "RG08",
                _("This person is not a member of the association."), "member")
        if not p.section_id:
            p.section_id = p.member.section_id
    if p.line_id:
        require(p.line.member_id == p.member_id, "RG08", _("This dues line is another member's."), "line")
        already = p.line.payments.filter(status="recorded").exclude(pk=p.pk).aggregate(s=Sum("amount"))["s"] or ZERO
        require(already + p.amount <= p.line.amount, "RG08", _("More than the amount due."), "amount")
    if p.pk:
        old = Payment.objects.get(pk=p.pk)
        require((old.amount, old.member_id, old.line_id) == (p.amount, p.member_id, p.line_id), "RG08",
                _("A recorded payment cannot be changed: cancel it and record it again."))
    else:
        assign_number(p, module=M, setting="numbering.receipt_pattern", name="receipt", on=p.date)


def after_payment(p: Payment) -> None:
    """RG08 the dues line, its call and the section cash book follow the payment."""
    for line in DuesLine.objects.filter(pk=p.line_id):
        paid = line.payments.filter(status="recorded").aggregate(s=Sum("amount"))["s"] or ZERO
        DuesLine.objects.filter(pk=line.pk).update(paid=paid, status="paid" if paid >= line.amount else "open")
        call = line.call
        DuesCall.objects.filter(pk=call.pk).update(
            collected=DuesLine.objects.filter(call=call).aggregate(s=Sum("paid"))["s"] or ZERO
        )
    entry = CashEntry.objects.filter(payment=p).first()
    if p.status == "recorded" and entry is None:
        CashEntry.objects.create(entity_id=p.entity_id, association_id=p.association_id, section_id=p.section_id,
                                 date=p.date, kind="income", category=p.get_kind_display(),
                                 label=f"{p.number} {p.member or p.payer}", amount=p.amount, currency=p.currency,
                                 payment=p, created_by_id=p.created_by_id)
    elif p.status == "cancelled" and entry is not None:
        entry.delete()


def waive_line(line: DuesLine, actor, data) -> dict:
    require(line.status == "open" and line.paid == ZERO, "RG08", _("Only an unpaid line can be waived."))
    require(bool((data.get("reason") or "").strip()), "RG08", _("A reason is required."), "reason")
    DuesLine.objects.filter(pk=line.pk).update(status="waived")
    return {"status": "waived"}


# ── RG09–RG11 meetings ───────────────────────────────────────────────────────────────────────
def validate_meeting(mt: Meeting) -> None:
    require(mt.organ.association_id == mt.association_id, "RG09",
            _("The organ belongs to another association."), "organ")


def guard_convene(mt: Meeting, actor, data) -> None:
    """RG09 the notice is sent at least P10 days before an assembly (P10 / 2 for the other organs)."""
    days = int(_p("meetings.notice_days", mt.entity_id) or 0)
    if mt.organ.kind != "assembly":
        days //= 2
    require((mt.starts_at.date() - _today()).days >= days, "RG09",
            _("Too late to convene: %(n)s days of notice are required.") % {"n": days})
    require(bool(mt.agenda.strip()), "RG09", _("The agenda is empty."))
    mt.convened_on = _today()


def voters(mt: Meeting):
    """RG09 who votes: active members with a voting category (up to date when P11)."""
    qs = Member.objects.filter(association_id=mt.association_id, status="active", category__votes=True)
    if mt.organ.kind != "assembly":
        today = mt.starts_at.date()
        ids = Mandate.objects.filter(organ=mt.organ, start__lte=today, ended_on__isnull=True).filter(
            Q(end__isnull=True) | Q(end__gte=today)).values_list("member_id", flat=True)
        qs = Member.objects.filter(pk__in=ids)
    elif mt.organ.section_id:
        qs = qs.filter(section_id__in=_section_tree(mt.organ.section))
    if _p("meetings.vote_requires_dues", mt.entity_id) and mt.organ.kind == "assembly":
        qs = [m for m in qs if is_up_to_date(m, mt.starts_at.date())]
    return list(qs)


def validate_attendance(a: MeetingAttendance) -> None:
    """RG10 a proxy holder is himself present, not represented, and holds at most P06 proxies."""
    require(a.meeting.status in ("convened", "held", "planned"), "RG10", _("The meeting is over."))
    if a.proxy_id:
        require(a.proxy_id != a.member_id, "RG10", _("A member cannot be his own proxy."), "proxy")
        holder = MeetingAttendance.objects.filter(meeting=a.meeting, member_id=a.proxy_id).first()
        require(holder is not None and holder.proxy_id is None, "RG10",
                _("The proxy holder must be present in person."), "proxy")
        held = MeetingAttendance.objects.filter(meeting=a.meeting, proxy_id=a.proxy_id).exclude(pk=a.pk).count()
        require(held < int(_p("meetings.max_proxies", a.entity_id) or 1), "RG10",
                _("This member already holds the maximum number of proxies."), "proxy")


def guard_open(mt: Meeting, actor, data) -> None:
    """RG09 quorum: present or represented voters ≥ quorum % of the voters (none on a second call)."""
    v = voters(mt)
    ids = {m.pk for m in v}
    mt.voters = len(v)
    mt.represented = MeetingAttendance.objects.filter(meeting=mt, member_id__in=ids).count()
    pct = mt.organ.quorum_percent if mt.organ.quorum_percent is not None else Decimal(
        str(_p("meetings.quorum_percent", mt.entity_id) or 50))
    mt.quorum_met = mt.second_call or (mt.voters > 0 and Decimal(mt.represented) * 100 >= pct * mt.voters)
    if not mt.quorum_met and not data.get("force"):
        require(False, "RG09", _("Quorum not met (%(r)s of %(v)s): convene a second call.")
                % {"r": mt.represented, "v": mt.voters})


def adopted(r: Resolution) -> bool:
    """RG11 simple: more for than against; two-thirds of the votes cast; unanimity: nobody against."""
    cast = r.votes_for + r.votes_against
    if r.majority == "two_thirds":
        return cast > 0 and r.votes_for * 3 >= cast * 2
    if r.majority == "unanimity":
        return r.votes_for > 0 and r.votes_against == 0
    return r.votes_for > r.votes_against


def validate_resolution(r: Resolution) -> None:
    require(r.meeting.status in ("held", "convened", "planned"), "RG11", _("The meeting is closed."))
    if r.meeting.status == "held":
        require(r.votes_for + r.votes_against + r.abstentions <= r.meeting.represented, "RG11",
                _("More votes than members present or represented."), "votes_for")
    r.adopted = adopted(r)


def guard_close(mt: Meeting, actor, data) -> None:
    require(bool(mt.minutes.strip()), "RG11", _("Write the minutes before closing."), "minutes")


def attendance_sheet(mt: Meeting, actor=None, data=None) -> dict:
    """R03 attendance sheet and result of the votes (annex of the minutes)."""
    rows = mt.attendances.select_related("member__contact", "proxy__contact")
    return {
        "meeting": mt.title,
        "date": mt.starts_at.isoformat(),
        "voters": mt.voters,
        "represented": mt.represented,
        "quorum_met": mt.quorum_met,
        "attendance": [{"member": str(a.member.contact), "proxy": str(a.proxy.contact) if a.proxy_id else ""}
                       for a in rows],
        "resolutions": [{"order": r.order, "title": r.title, "for": r.votes_for, "against": r.votes_against,
                         "abstentions": r.abstentions, "adopted": r.adopted} for r in mt.resolutions.all()],
    }


# ── RG12 elections ───────────────────────────────────────────────────────────────────────────
def validate_candidacy(c: Candidacy) -> None:
    """RG12 an eligible candidate: active, eligible category, up to date; only while the election is open."""
    m = c.member
    require(c.election.status in ("open", "voting"), "RG12", _("The election is closed."))
    if c.election.status == "open" and not c.pk:
        require(m.status == "active" and m.category.eligible, "RG12", _("This member cannot stand."), "member")
        require(is_up_to_date(m), "RG12", _("A candidate must be up to date with his dues."), "member")
    require(m.association_id == c.election.association_id, "RG12", _("Not a member of the association."), "member")


def guard_proclaim(el: Election, actor, data) -> None:
    """RG12 the candidate with most votes wins each office; outgoing holders' mandates end; new mandates start."""
    offices = {c.office_id for c in el.candidacies.all()}
    require(bool(offices), "RG12", _("No candidacy."))
    for office_id in offices:
        ranked = list(el.candidacies.filter(office_id=office_id).order_by("-votes"))
        require(len(ranked) == 1 or ranked[0].votes > ranked[1].votes, "RG12",
                _("Tie for %(o)s: hold a second round.") % {"o": ranked[0].office.name})
        win = ranked[0]
        Candidacy.objects.filter(pk=win.pk).update(elected=True)
        if win.office.unique_holder:
            Mandate.objects.filter(organ=el.organ, office_id=office_id, ended_on__isnull=True).update(ended_on=el.date)
        Mandate.objects.create(entity_id=el.entity_id, organ=el.organ, office_id=office_id, member_id=win.member_id,
                               start=el.date, end=add_months(el.date, win.office.term_months), election=el,
                               created_by=actor)


# ── RG13 solidarity ──────────────────────────────────────────────────────────────────────────
def validate_aid(r: SolidarityRequest) -> None:
    """RG13 active member admitted for P08 days, up to date, within the yearly limit of the kind of aid."""
    m = r.member
    require(r.event_date <= _today(), "RG13", _("The date is in the future."), "event_date")
    if r.pk:
        return
    require(m.status == "active", "RG13", _("Only an active member can receive aid."), "member")
    wait = int(_p("solidarity.waiting_days", r.entity_id) or 0)
    require(m.admitted_on is not None and (r.event_date - m.admitted_on).days >= wait, "RG13",
            _("Waiting period not over (%(n)s days after admission).") % {"n": wait}, "member")
    require(is_up_to_date(m), "RG13", _("The member has unpaid dues."), "member")
    used = SolidarityRequest.objects.filter(member=m, kind=r.kind, event_date__year=r.event_date.year).exclude(
        status="rejected").count()
    require(used < r.kind.max_per_year, "RG13", _("Yearly limit reached for this kind of aid."), "kind")
    assign_number(r, module=M, setting="numbering.aid_pattern", name="aid", on=r.event_date)


def guard_approve_aid(r: SolidarityRequest, actor, data) -> None:
    amount = Decimal(str(data.get("amount") or r.kind.amount))
    require(amount > ZERO, "RG13", _("Give the amount granted."), "amount")
    r.amount_granted = amount


def effect_pay_aid(r: SolidarityRequest, actor, data) -> None:
    r.paid_on = _today()
    CashEntry.objects.create(entity_id=r.entity_id, association_id=r.member.association_id,
                             section_id=r.member.section_id, date=r.paid_on, kind="expense",
                             category="Solidarité", label=f"{r.number} {r.kind.name} — {r.member}",
                             amount=r.amount_granted, created_by=actor)


# ── RG14 activities and cash book ────────────────────────────────────────────────────────────
def validate_activity(a: Activity) -> None:
    require(not a.end or a.end >= a.start, "RG14", _("The end is before the start."), "end")


def validate_cash(c: CashEntry) -> None:
    require(c.amount > ZERO, "RG14", _("The amount must be positive."), "amount")
    require(c.date <= _today(), "RG14", _("The date is in the future."), "date")
    if c.section_id:
        require(c.section.association_id == c.association_id, "RG14",
                _("The section belongs to another association."), "section")


def refresh_activity(activity_id) -> None:
    if activity_id:
        Activity.objects.filter(pk=activity_id).update(spent=CashEntry.objects.filter(
            activity_id=activity_id, kind="expense", archived_at__isnull=True).aggregate(s=Sum("amount"))["s"] or ZERO)


def financial_report(a: Association, actor=None, data=None) -> dict:
    """R02 financial report for the general assembly: receipts and expenses per section and category."""
    year = int((data or {}).get("year") or _today().year)
    qs = CashEntry.objects.filter(association=a, date__year=year, archived_at__isnull=True)
    rows = list(qs.values("section__name", "kind", "category").annotate(total=Sum("amount"))
                .order_by("section__name", "kind", "category"))
    income = qs.filter(kind="income").aggregate(s=Sum("amount"))["s"] or ZERO
    expense = qs.filter(kind="expense").aggregate(s=Sum("amount"))["s"] or ZERO
    return {
        "association": a.name,
        "year": year,
        "lines": [{"section": r["section__name"] or "Bureau central", "kind": r["kind"], "category": r["category"],
                   "total": str(r["total"])} for r in rows],
        "income": str(income),
        "expense": str(expense),
        "balance": str(income - expense),
    }


def membership_report(a: Association, actor=None, data=None) -> dict:
    """R04 members per section and category, share up to date."""
    act = list(Member.objects.filter(association=a, status="active").select_related("section", "category"))
    by = {}
    for m in act:
        key = (m.section.name if m.section_id else "—", m.category.name)
        row = by.setdefault(key, {"section": key[0], "category": key[1], "members": 0, "up_to_date": 0})
        row["members"] += 1
        row["up_to_date"] += is_up_to_date(m)
    return {"association": a.name, "active": len(act), "rows": list(by.values())}


# ── RG15 remittance ──────────────────────────────────────────────────────────────────────────
def compute_remittance(sec: Section, actor, data) -> dict:
    """RG15 share of the dues collected by the section over a period, owed to its parent section."""
    require(sec.parent_id is not None, "RG15", _("This section has no parent section."))
    require(sec.remittance_rate > ZERO, "RG15", _("No remittance rate on this section."))
    start = dt.date.fromisoformat(data["period_start"])
    end = dt.date.fromisoformat(data["period_end"])
    require(end >= start, "RG15", _("The end is before the start."), "period_end")
    require(not Remittance.objects.filter(section=sec, period_start__lte=end, period_end__gte=start).exists(),
            "RG15", _("A remittance already covers this period."))
    base = Payment.objects.filter(section=sec, status="recorded", kind__in=("dues", "entry"),
                                  date__range=(start, end)).aggregate(s=Sum("amount"))["s"] or ZERO
    r = Remittance.objects.create(entity_id=sec.entity_id, section=sec, parent=sec.parent, period_start=start,
                                  period_end=end, base=base, rate=sec.remittance_rate,
                                  amount=(base * sec.remittance_rate / 100).quantize(Decimal("1")), created_by=actor)
    return {"id": r.pk, "base": str(base), "amount": str(r.amount)}


def effect_pay_remittance(r: Remittance, actor, data) -> None:
    r.paid_on = _today()
    label = f"Quote-part {r.period_start:%m/%Y}–{r.period_end:%m/%Y}"
    for sec, kind in ((r.section, "expense"), (r.parent, "income")):
        if r.amount > ZERO:
            CashEntry.objects.create(entity_id=r.entity_id, association_id=sec.association_id, section=sec,
                                     date=r.paid_on, kind=kind, category="Quote-part",
                                     label=f"{label} {r.section.name}", amount=r.amount, created_by=actor)


# ── RG16–RG18 filings, tontines, political parties ───────────────────────────────────────────
def overdue_filings(*, entity_id: int) -> list[dict]:
    from .models import LegalFiling

    return [{"association": str(f.association), "kind": f.get_kind_display(), "due_on": f.due_on.isoformat()}
            for f in LegalFiling.objects.filter(entity_id=entity_id, status="todo", due_on__lt=_today())]


def validate_tontine(t: TontineLink) -> None:
    """RG17 the tontine exists in the tontines module of the same entity (when that module is installed)."""
    if apps.is_installed("modules.tontines"):
        Tontine = apps.get_model("omni_tontines", "Tontine")
        require(Tontine.objects.filter(entity_id=t.entity_id, pk=t.tontine_ref).exists(), "RG17",
                _("No such tontine in this entity."), "tontine_ref")


def validate_investiture(i: Investiture) -> None:
    """RG18 only a political party invests candidates, among its active members; one per list position."""
    require(i.association.type.is_party, "RG18", _("Only a political party invests candidates."), "association")
    require(i.member.association_id == i.association_id and i.member.status == "active", "RG18",
            _("The candidate must be an active member of the party."), "member")
    if i.list_position:
        require(not Investiture.objects.filter(
            association=i.association, ballot=i.ballot, year=i.year, constituency=i.constituency,
            list_position=i.list_position, running_mate=i.running_mate, status__in=("proposed", "invested"),
        ).exclude(pk=i.pk).exists(), "RG18", _("This position on the list is taken."), "list_position")


def lists_by_constituency(a: Association, actor=None, data=None) -> dict:
    """R05 the party's lists of candidates per election and constituency."""
    rows = (Investiture.objects.filter(association=a, status__in=("proposed", "invested"))
            .select_related("member__contact").order_by("year", "ballot", "constituency", "list_position"))
    out: dict[str, list] = {}
    for i in rows:
        out.setdefault(f"{i.get_ballot_display()} {i.year} — {i.constituency}", []).append(
            {"position": i.list_position, "candidate": str(i.member.contact), "substitute": i.running_mate,
             "status": i.status})
    return {"party": a.name, "lists": out}


def counts(*, entity_id: int) -> dict:
    return dict(Member.objects.filter(entity_id=entity_id).values_list("status").annotate(n=Count("id")))
