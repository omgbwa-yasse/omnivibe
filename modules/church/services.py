"""Rules of module 145 (RG01–RG12): membership life cycle, households, registers, attendance,
gifts and receipts, pledges, giving statements, pastoral follow-up."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import assign_number, require

from .models import (
    Appointment,
    Attendance,
    Campaign,
    CellReport,
    ChurchTransfer,
    Contribution,
    Enrollment,
    Fund,
    GroupMembership,
    Member,
    Pledge,
    PrayerRequest,
    SacramentRecord,
    Service,
    StepProgress,
    Testimony,
)

M = "church"
ZERO = Decimal("0")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _age(birth: dt.date, on: dt.date) -> int:
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))


def validate_member(m: Member) -> None:
    """RG01 one record per person; birth and first visit not in the future; one head per household."""
    today = timezone.localdate()
    require(
        not Member.objects.filter(entity_id=m.entity_id, contact_id=m.contact_id).exclude(pk=m.pk).exists(),
        "RG01",
        _("This person already has a member record."),
        "contact",
    )
    for f in ("birth_date", "first_visit"):
        require(not getattr(m, f) or getattr(m, f) <= today, "RG01", _("The date is in the future."), f)
    if m.household_id and m.household_role == "head":
        require(
            not m.household.members.filter(household_role="head").exclude(pk=m.pk).exists(),
            "RG01",
            _("The household already has a head."),
            "household_role",
        )


def guard_admit(m: Member, actor, data) -> None:
    """RG02 admission as member: minimum age (P02) and, when P03, a baptism recorded."""
    if m.birth_date:
        require(
            _age(m.birth_date, timezone.localdate()) >= int(_p("membership.min_age", m.entity_id) or 0),
            "RG02",
            _("Below the minimum age for membership."),
        )
    if _p("membership.require_baptism", m.entity_id):
        require(m.sacraments.filter(type__code="bapteme").exists(), "RG02", _("No baptism recorded."))
    assign_number(m, module=M, setting="numbering.member_pattern", name="member")
    m.joined_on = timezone.localdate()


def effect_leave(m: Member, actor, data) -> None:
    """RG03 a member who leaves (transfer, death) leaves his groups."""
    GroupMembership.objects.filter(member=m, left_on__isnull=True).update(left_on=timezone.localdate())


def validate_membership(gm: GroupMembership) -> None:
    require(gm.member.status not in Member.FINAL, "RG03", _("This person is no longer in the church."))
    require(not gm.left_on or gm.left_on >= gm.joined_on, "RG03", _("Leaving is before joining."), "left_on")


def validate_sacrament(r: SacramentRecord) -> None:
    """RG04 register entry: not in the future, received once when the type says so, marriage needs a
    spouse; numbered in the register of its type (prefix + year + sequence)."""
    require(r.date <= timezone.localdate(), "RG04", _("The date is in the future."), "date")
    if r.type.once:
        require(
            not SacramentRecord.objects.filter(member=r.member, type=r.type).exclude(pk=r.pk).exists(),
            "RG04",
            _("Already recorded for this person."),
            "member",
        )
    if r.type.code == "mariage":
        require(r.spouse_id is not None and r.spouse_id != r.member_id, "RG04", _("Give the spouse."), "spouse")
    if r.pk:
        old = SacramentRecord.objects.get(pk=r.pk)
        require(
            (old.type_id, old.member_id, old.date) == (r.type_id, r.member_id, r.date),
            "RG04",
            _("A register entry cannot be changed; add a note instead."),
        )
    else:
        assign_number(
            r,
            module=M,
            setting="numbering.register_pattern",
            name=f"register.{r.type.code}",
            on=r.date,
            type_code=r.type.prefix or r.type.code.upper(),
        )


def certificate(r: SacramentRecord, actor=None, data=None) -> dict:
    """R02 certificate drawn from the register (printed with the document templates, module 121)."""
    return {
        "title": f"Certificat de {r.type.name.lower()}",
        "number": r.number,
        "person": str(r.member.contact),
        "spouse": str(r.spouse.contact) if r.spouse_id else None,
        "date": r.date.isoformat(),
        "place": r.place,
        "officiant": r.officiant,
        "witnesses": r.witnesses,
    }


def attestation(m: Member, actor=None, data=None) -> dict:
    """R03 membership attestation."""
    require(m.status == "member", "RG02", _("This person is not a member."))
    return {
        "title": "Attestation d'appartenance",
        "number": m.number,
        "person": str(m.contact),
        "since": m.joined_on.isoformat() if m.joined_on else None,
        "groups": [g.group.name for g in m.groups.filter(left_on__isnull=True).select_related("group")],
    }


def mark_attendance(svc: Service, actor, data) -> dict:
    """A06 roll call: list of present members (replaces the previous list)."""
    ids = [int(i) for i in data.get("member_ids", [])]
    present = Member.objects.filter(entity_id=svc.entity_id, pk__in=ids)
    Attendance.objects.filter(service=svc).exclude(member__in=present).delete()
    for m in present:
        Attendance.objects.get_or_create(entity_id=svc.entity_id, service=svc, member=m)
    return {"present": present.count()}


def validate_gift(g: Contribution) -> None:
    """RG06 gift: positive, not in the future, tithes are personal (P05); pledge of the same giver and fund;
    a recorded gift is frozen (cancel it instead)."""
    require(g.amount > ZERO, "RG06", _("The amount must be positive."), "amount")
    require(g.date <= timezone.localdate(), "RG06", _("The date is in the future."), "date")
    if g.fund.is_tithe and _p("giving.tithe_named", g.entity_id):
        require(g.member_id is not None, "RG06", _("A tithe is recorded in the giver's name."), "member")
    if g.pledge_id:
        require(
            g.pledge.member_id == g.member_id and g.pledge.fund_id == g.fund_id,
            "RG07",
            _("The pledge is not this giver's for this fund."),
            "pledge",
        )
    if g.campaign_id:
        require(g.campaign.status == "open" and g.campaign.fund_id == g.fund_id, "RG14",
                _("The campaign is closed or collects for another fund."), "campaign")
    if g.pk:
        old = Contribution.objects.get(pk=g.pk)
        require(
            (old.amount, old.fund_id, old.member_id) == (g.amount, g.fund_id, g.member_id),
            "RG06",
            _("A recorded gift cannot be changed: cancel it and record it again."),
        )
    else:
        assign_number(g, module=M, setting="numbering.receipt_pattern", name="receipt", on=g.date)


def after_gift(g: Contribution) -> None:
    """RG07 pledge paid and service collected are kept up to date."""
    for pledge in Pledge.objects.filter(pk=g.pledge_id):
        pledge.paid = pledge.payments.filter(status="recorded").aggregate(s=Sum("amount"))["s"] or ZERO
        Pledge.objects.filter(pk=pledge.pk).update(paid=pledge.paid)
    for camp in Campaign.objects.filter(pk=g.campaign_id):
        Campaign.objects.filter(pk=camp.pk).update(
            raised=camp.gifts.filter(status="recorded").aggregate(s=Sum("amount"))["s"] or ZERO
        )
    for svc in Service.objects.filter(pk=g.service_id):
        Service.objects.filter(pk=svc.pk).update(
            collected=svc.gifts.filter(status="recorded").aggregate(s=Sum("amount"))["s"] or ZERO
        )


def effect_cancel_gift(g: Contribution, actor, data) -> None:
    """RG07 a cancelled gift no longer counts (recomputed when the workflow saves it)."""


def giving_statement(m: Member, actor=None, data=None) -> dict:
    """R04 yearly giving statement of a member (receipt for the giver, by fund)."""
    year = int((data or {}).get("year") or timezone.localdate().year)
    qs = m.gifts.filter(status="recorded", date__year=year)
    by_fund = [
        {"fund": r["fund__name"], "total": str(r["s"])}
        for r in qs.values("fund__name").annotate(s=Sum("amount")).order_by("fund__name")
    ]
    return {
        "member": str(m.contact),
        "year": year,
        "funds": by_fund,
        "total": str(qs.aggregate(s=Sum("amount"))["s"] or ZERO),
    }


def absentees(*, entity_id: int) -> list[dict]:
    """R05 / N05 members absent for P04 weeks (pastoral follow-up)."""
    since = timezone.localdate() - dt.timedelta(weeks=int(_p("attendance.absence_weeks", entity_id) or 4))
    seen = set(
        Attendance.objects.filter(entity_id=entity_id, service__date__gte=since).values_list("member_id", flat=True)
    )
    return [
        {"member_id": m.pk, "member": str(m.contact), "number": m.number}
        for m in Member.objects.filter(entity_id=entity_id, status="member").select_related("contact")
        if m.pk not in seen
    ]


def attendance_trend(*, entity_id: int, weeks: int = 12) -> list[dict]:
    """R06 head count per service over the last weeks."""
    since = timezone.localdate() - dt.timedelta(weeks=weeks)
    return [
        {"date": s.date.isoformat(), "type": str(s.type), "headcount": s.headcount, "collected": str(s.collected)}
        for s in Service.objects.filter(entity_id=entity_id, date__gte=since).select_related("type").order_by("date")
    ]


def pledge_progress(p: Pledge, actor=None, data=None) -> dict:
    pct = (p.paid / p.amount * 100).quantize(Decimal("0.1")) if p.amount else ZERO
    return {"promised": str(p.amount), "paid": str(p.paid), "remaining": str(p.amount - p.paid), "percent": str(pct)}


def validate_prayer(pr: PrayerRequest) -> None:
    require(pr.member_id or pr.requester.strip(), "RG10", _("Give the requester."), "requester")


def group_counts(*, entity_id: int) -> list[dict]:
    return list(
        GroupMembership.objects.filter(entity_id=entity_id, left_on__isnull=True)
        .values("group__name")
        .annotate(n=Count("id"))
        .order_by("group__name")
    )



# ── E1 integration of visitors (RG13) ────────────────────────────────────────────────────────
def validate_enrollment(en: Enrollment) -> None:
    """RG13 one path in progress at a time per person; the steps are planned from the start date."""
    require(en.member.status not in Member.FINAL, "RG13", _("This person is no longer in the church."), "member")
    require(not Enrollment.objects.filter(member=en.member, status="running").exclude(pk=en.pk).exists(), "RG13",
            _("This person already follows a path."), "member")


def plan_steps(en: Enrollment) -> None:
    for st in en.path.steps.all():
        StepProgress.objects.get_or_create(enrollment=en, step=st, defaults={
            "entity_id": en.entity_id, "due_on": en.started_on + dt.timedelta(days=st.days_after)})


def start_path(m: Member, actor, data) -> dict:
    from .models import IntegrationPath

    path = IntegrationPath.objects.filter(entity_id=m.entity_id, pk=data.get("path_id")).first() or \
        IntegrationPath.objects.filter(entity_id=m.entity_id, is_default=True, is_active=True).first()
    require(path is not None, "RG13", _("Choose an integration path."), "path_id")
    en = Enrollment(entity_id=m.entity_id, member=m, path=path, started_on=timezone.localdate(),
                    mentor_id=data.get("mentor_id") or getattr(actor, "pk", None), created_by=actor)
    validate_enrollment(en)
    en.save()
    return {"enrollment_id": en.pk, "steps": en.progress.count()}


def complete_step(sp: StepProgress, actor, data) -> dict:
    """RG13 a step done; the last one completes the path (a visitor then becomes a regular attender)."""
    require(sp.done_on is None, "RG13", _("This step is already done."))
    StepProgress.objects.filter(pk=sp.pk).update(done_on=timezone.localdate(), notes=data.get("notes", sp.notes))
    en = sp.enrollment
    if not en.progress.filter(done_on__isnull=True).exists():
        Enrollment.objects.filter(pk=en.pk).update(status="done")
        Member.objects.filter(pk=en.member_id, status="visitor").update(status="regular")
    return {"remaining": en.progress.filter(done_on__isnull=True).count()}


def overdue_steps(*, entity_id: int) -> list[dict]:
    """N06 steps late in a running path (for the follow-up team)."""
    return [{"member": str(sp.enrollment.member), "step": sp.step.name, "due_on": sp.due_on.isoformat()}
            for sp in StepProgress.objects.filter(entity_id=entity_id, done_on__isnull=True, enrollment__status="running",
                                                  due_on__lt=timezone.localdate()).select_related("step", "enrollment__member__contact")]


# ── E2 cells (RG15) ──────────────────────────────────────────────────────────────────────────
def validate_cell_report(r: CellReport) -> None:
    require(r.group.kind.code == "cellule", "RG15", _("Reports are for prayer cells."), "group")
    require(r.date <= timezone.localdate(), "RG15", _("The date is in the future."), "date")
    require(r.offering >= ZERO, "RG15", _("The offering cannot be negative."), "offering")


def cell_summary(*, entity_id: int, weeks: int = 8) -> list[dict]:
    """R07 per cell over the last weeks: reports, average attendance, guests, decisions."""
    since = timezone.localdate() - dt.timedelta(weeks=weeks)
    from django.db.models import Avg

    return list(CellReport.objects.filter(entity_id=entity_id, date__gte=since).values("group__name").annotate(
        reports=Count("id"), present=Avg("present"), guests=Sum("guests"), decisions=Sum("decisions"))
        .order_by("group__name"))


# ── E4 appointments (RG16) ───────────────────────────────────────────────────────────────────
def validate_appointment(a: Appointment) -> None:
    """RG16 not in the past; a pastor cannot have two booked appointments at the same time."""
    if not a.pk:
        require(a.starts_at >= timezone.now(), "RG16", _("The time is past."), "starts_at")
    end = a.starts_at + dt.timedelta(minutes=a.minutes)
    for other in Appointment.objects.filter(pastor_id=a.pastor_id, status="booked",
                                            starts_at__date=a.starts_at.date()).exclude(pk=a.pk):
        o_end = other.starts_at + dt.timedelta(minutes=other.minutes)
        require(end <= other.starts_at or a.starts_at >= o_end, "RG16",
                _("The pastor already has an appointment at that time."), "starts_at")


# ── E5 campaigns and accounting (RG14) ───────────────────────────────────────────────────────
def validate_campaign(c: Campaign) -> None:
    require(c.goal > ZERO, "RG14", _("Give the goal."), "goal")
    require(c.end >= c.start, "RG14", _("The end is before the start."), "end")


def campaign_progress(c: Campaign, actor=None, data=None) -> dict:
    pct = (c.raised / c.goal * 100).quantize(Decimal("0.1")) if c.goal else ZERO
    return {"goal": str(c.goal), "raised": str(c.raised), "percent": str(pct),
            "givers": c.gifts.filter(status="recorded").exclude(member=None).values("member").distinct().count()}


def post_to_accounting(f: Fund, actor, data) -> dict:
    """RG17 the gifts of a fund over a period go to the accounts: debit cash (P08), credit the fund's account."""
    require(apps_installed("modules.accounting"), "RG17", _("The Accounting module is not installed."))
    require(bool(f.account_code), "RG17", _("Give the accounting account of the fund."), "account_code")
    start = dt.date.fromisoformat(data["start"])
    end = dt.date.fromisoformat(data["end"])
    qs = Contribution.objects.filter(entity_id=f.entity_id, fund=f, status="recorded", posted_ref="",
                                     date__range=(start, end))
    total = qs.aggregate(s=Sum("amount"))["s"] or ZERO
    require(total > ZERO, "RG17", _("No gift to post over this period."))
    from modules.accounting import services as acc

    cash = str(_p("accounting.cash_account", f.entity_id) or "571")
    entry = acc.post_entry(actor=None, entity_id=f.entity_id, journal_code="OD", date=end,
                           label=f"Dons {f.name} du {start:%d/%m/%Y} au {end:%d/%m/%Y}",
                           lines=[acc.LineIn(cash, debit=total), acc.LineIn(f.account_code, credit=total)],
                           source="church.gifts", source_ref=f"{f.pk}:{start}:{end}")
    qs.update(posted_ref=str(entry.pk))
    return {"entry": str(entry.pk), "total": str(total)}


def apps_installed(name: str) -> bool:
    from django.apps import apps

    return apps.is_installed(name)


# ── E6 network of churches (RG18) ────────────────────────────────────────────────────────────
def transfer_to_church(m: Member, actor, data) -> dict:
    """RG18 the member moves to another church of the network: a record is opened there (status regular, previous
    church and sacraments noted), and he is marked transferred here."""
    from omni.core.models import Entity
    from omni.core.permissions import ensure_perm

    target = Entity.objects.filter(pk=data.get("entity_id")).exclude(pk=m.entity_id).first()
    require(target is not None, "RG18", _("Choose the church of destination."), "entity_id")
    require(m.status not in Member.FINAL, "RG18", _("This person is no longer in the church."))
    ensure_perm(actor, "church.add_member", entity_id=target.pk)
    from modules.contacts.services.contact import create_contact

    c = m.contact
    person = create_contact(actor=actor, entity_id=target.pk, kind="person", name=c.name, allow_duplicate=True,
                            **{k: getattr(c, k) for k in ("phone", "email", "address", "city") if getattr(c, k)})
    acts = "; ".join(f"{r.type.name} le {r.date:%d/%m/%Y} ({r.number})" for r in m.sacraments.select_related("type"))
    new = Member.objects.create(entity=target, contact=person, sex=m.sex, birth_date=m.birth_date,
                                first_visit=timezone.localdate(), previous_church=str(m.entity),
                                occupation=m.occupation, skills=m.skills, status="regular", created_by=actor,
                                status_reason=f"Transféré de {m.entity}. Actes : {acts}"[:2000])
    ChurchTransfer.objects.create(entity_id=m.entity_id, member=m, to_entity_id=target.pk, to_member_ref=str(new.pk),
                                  date=timezone.localdate(), letter=data.get("letter", ""), created_by=actor)
    from .workflows import member_flow

    member_flow.run(m, "transfer", actor=actor, data={"reason": f"Transfert vers {target}"})
    return {"new_member_id": new.pk, "church": str(target)}


def network_summary(*, entity_ids: list[int]) -> list[dict]:
    """R08 consolidated figures of the churches of a network."""
    from omni.core.models import Entity

    month = timezone.localdate().replace(day=1)
    out = []
    for e in Entity.objects.filter(pk__in=entity_ids):
        last = Service.objects.filter(entity_id=e.pk).order_by("-date").first()
        out.append({"church": e.name, "members": Member.objects.filter(entity_id=e.pk, status="member").count(),
                    "attendance": last.headcount if last else 0,
                    "gifts_month": str(Contribution.objects.filter(entity_id=e.pk, status="recorded",
                                                                   date__gte=month).aggregate(s=Sum("amount"))["s"]
                                       or ZERO)})
    return out


# ── E7 testimonies (RG19) ────────────────────────────────────────────────────────────────────
def validate_testimony(t: Testimony) -> None:
    require(t.member_id or t.author.strip(), "RG19", _("Give the author."), "author")
    require(t.date <= timezone.localdate(), "RG19", _("The date is in the future."), "date")
