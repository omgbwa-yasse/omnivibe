"""Module 126 — services. Rules:
RG01 receivables = posted, unmatched lines of the customer accounts; unmatched credits settle the oldest items.
RG02 a case opens for a customer whose overdue amount reaches P04, with the default scenario.
RG03 at most one reminder per case and per day: the next step whose delay (days after the oldest due date) has
     passed; a step marked "escalate" proposes litigation (never automatic).
RG04 an open dispute suspends the reminders of the case.
RG05 an open promise suspends them until its date + P03 days; then kept when the payments received since it was
     made cover it (after the earlier promises), otherwise broken and the reminders resume.
RG06 a case whose overdue amount is nil is closed by the run; a new case opens if the customer falls late again.
RG07 hand-over to litigation needs a reason; reminders stop.
RG08 interest P01 (yearly rate × days late / 365) and fixed indemnity P02 are shown in the reminders.
"""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import ensure_perm, has_perm

from . import events, interop
from . import permissions as P
from . import settings as S
from .defaults import install
from .models import Case, Dispute, Promise, Reminder, Scenario, Step

ZERO = Decimal("0")
UNIT = Decimal("1")


def can(actor, entity_id: int) -> list[str]:
    return [p for p in P.ALL if has_perm(actor, p, entity_id=entity_id)]


def _invalid(field: str, message: str) -> ValidationError:
    return ValidationError({field: [message]})


def _money(value, field: str = "amount") -> Decimal:
    try:
        v = Decimal(str(value).replace(" ", "").replace(",", ".").strip())
    except (ArithmeticError, ValueError):
        raise _invalid(field, _("Enter an amount.")) from None
    if v <= 0:
        raise _invalid(field, _("Enter a positive amount."))
    return v.quantize(Decimal("0.01"))


def _fmt(v: Decimal, currency: str) -> str:
    return f"{v.quantize(UNIT, ROUND_HALF_UP):,}".replace(",", " ") + f" {currency}"


def _default_scenario(entity_id: int) -> Scenario:
    sc = Scenario.objects.filter(entity_id=entity_id, is_default=True, is_active=True).first()
    if sc is None:
        install(entity_id)
        sc = Scenario.objects.get(entity_id=entity_id, is_default=True)
    return sc


def _refresh(case: Case, acc: interop.Account | None, on: dt.date) -> None:
    case.balance = acc.balance if acc else ZERO
    case.overdue = acc.overdue(on) if acc else ZERO
    case.oldest_due = acc.oldest_due(on) if acc else None


def render(step: Step, case: Case, on: dt.date) -> tuple[str, str]:
    """RG08 — fill the step text."""
    entity = Entity.objects.get(pk=case.entity_id)
    cur = entity.currency or "XAF"
    days = (on - case.oldest_due).days if case.oldest_due else 0
    interest = (case.overdue * S.interest_rate(case.entity_id) / 100 * days / 365) if days > 0 else ZERO
    values = {"partner": case.partner_name, "overdue": _fmt(case.overdue, cur),
              "oldest_due": case.oldest_due.strftime("%d/%m/%Y") if case.oldest_due else "—", "days": str(days),
              "interest": _fmt(interest, cur), "indemnity": _fmt(S.fixed_indemnity(case.entity_id), cur),
              "entity": entity.name}
    out = []
    for text in (step.subject, step.body):
        for k, v in values.items():
            text = text.replace("{" + k + "}", v)
        out.append(text)
    return out[0], out[1]


# ---------- nightly run (RG02, RG03, RG05, RG06) ----------

@transaction.atomic
def run(*, actor, entity_id: int, on: dt.date | None = None) -> dict:
    """F04 — open cases, check promises, generate reminders, close settled cases. `actor=None` for the nightly
    command."""
    if actor is not None:
        ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    on = on or timezone.localdate()
    accounts = interop.receivables(entity_id)
    floor = max(S.min_overdue(entity_id), Decimal("0.01"))
    stats = {"opened": 0, "reminders": 0, "closed": 0, "kept": 0, "broken": 0, "emailed": 0}
    auto: list[Reminder] = []
    cases = {c.partner_ref: c for c in Case.objects.select_for_update().filter(entity_id=entity_id,
                                                                               status__in=Case.OPEN)}
    for ref, acc in accounts.items():
        if ref not in cases and acc.overdue(on) >= floor:
            c = Case(entity_id=entity_id, partner_ref=ref, partner_name=acc.partner_name,
                     scenario=_default_scenario(entity_id))
            _refresh(c, acc, on)
            c.save()
            cases[ref] = c
            stats["opened"] += 1
            events.emit(events.CASE_OPENED, entity_id=entity_id, case_id=str(c.pk), partner_ref=ref,
                        overdue=str(c.overdue))
    grace = dt.timedelta(days=S.promise_grace_days(entity_id))
    for ref, c in cases.items():
        _refresh(c, accounts.get(ref), on)
        if c.overdue <= 0 and c.status != Case.Status.LEGAL:                          # RG06
            c.status, c.closed_at = Case.Status.CLOSED, timezone.now()
            c.save()
            c.promises.filter(state=Promise.State.OPEN).update(state=Promise.State.KEPT)
            c.reminders.filter(state=Reminder.State.TO_SEND).update(state=Reminder.State.CANCELLED)
            stats["closed"] += 1
            events.emit(events.CASE_CLOSED, entity_id=entity_id, case_id=str(c.pk), partner_ref=ref)
            continue
        if c.status == Case.Status.PROMISED:                                         # RG05
            for p in c.promises.filter(state=Promise.State.OPEN, due_on__lt=on - grace).order_by("due_on"):
                since = p.created_at.date()
                earlier = sum((x.amount for x in c.promises.exclude(state=Promise.State.CANCELLED)
                               .filter(due_on__lt=p.due_on, created_at__date__gte=since)), ZERO)
                if interop.paid_since(entity_id, ref, since) - earlier >= p.amount:
                    p.state = Promise.State.KEPT
                    stats["kept"] += 1
                else:
                    p.state = Promise.State.BROKEN
                    stats["broken"] += 1
                    events.emit(events.PROMISE_BROKEN, entity_id=entity_id, case_id=str(c.pk),
                                promise_id=str(p.pk), amount=str(p.amount))
                p.save(update_fields=["state", "updated_at"])
            if not c.promises.filter(state=Promise.State.OPEN).exists():
                c.status = Case.Status.ACTIVE
        if c.status == Case.Status.ACTIVE and c.oldest_due and not c.reminders.filter(date=on).exists():  # RG03
            days = (on - c.oldest_due).days
            step = (c.scenario.steps.filter(level__gt=c.level, days_after_due__lte=days).order_by("level").first())
            if step is not None:
                subject, body = render(step, c, on)
                r = Reminder.objects.create(entity_id=entity_id, case=c, level=step.level, channel=step.channel,
                                        date=on, amount=c.overdue, subject=subject, body=body)
                if step.channel == "email" and S.auto_email(entity_id):                 # P06
                    auto.append(r)
                c.level = step.level
                c.suggest_legal = c.suggest_legal or step.escalate
                stats["reminders"] += 1
        c.save()
    for r in auto:
        try:
            send_reminder(actor=None, reminder=r)
            stats["emailed"] += 1
        except ValidationError:
            pass  # no address or SMTP error: stays to send, with the reason
    return stats


# ---------- reminders ----------

def recipient(case: Case) -> str:
    """Email of the case if set, else the customer's email in Contacts."""
    return case.email or interop.contact_email(case.entity_id, case.partner_ref, case.partner_name)


def _email(reminder: Reminder) -> str:
    """F05a — email the reminder through the messaging settings (SMTP of module 5). Raises on failure."""
    to = recipient(reminder.case)
    if not to:
        raise _invalid("email", _("No email address for this customer: add it to the case or to the contact."))
    try:
        send_mail(subject=reminder.subject, message=reminder.body, from_email=None, recipient_list=[to])
    except Exception as exc:  # noqa: BLE001 — SMTP error: the reminder stays to send, with the reason
        reminder.error = str(exc)[:255]
        reminder.save(update_fields=["error", "updated_at"])
        raise _invalid("email", _("The email could not be sent: %(error)s") % {"error": reminder.error}) from exc
    return to


def send_reminder(*, actor, reminder: Reminder) -> Reminder:
    """F05 — email reminders are really emailed; letters, calls and SMS are marked done by the collector.
    `actor=None` for the nightly run (P06)."""
    if actor is not None:
        ensure_perm(actor, P.MANAGE, entity_id=reminder.entity_id)
    if reminder.state != Reminder.State.TO_SEND:
        raise InvalidTransition(reminder.state, "send")
    if reminder.channel == "email":
        reminder.sent_to = _email(reminder)
    reminder.state, reminder.sent_at, reminder.sent_by = Reminder.State.SENT, timezone.now(), actor
    reminder.error = ""
    reminder.save(update_fields=["state", "sent_at", "sent_by", "sent_to", "error", "updated_at"])
    audit.log(actor=actor, action="collections.reminder_sent", obj=reminder, entity_id=reminder.entity_id,
              data={"channel": reminder.channel, "sent_to": reminder.sent_to})
    events.emit(events.REMINDER_SENT, entity_id=reminder.entity_id, reminder_id=str(reminder.pk),
                case_id=str(reminder.case_id), level=reminder.level, channel=reminder.channel)
    return reminder


def cancel_reminder(*, actor, reminder: Reminder) -> Reminder:
    ensure_perm(actor, P.MANAGE, entity_id=reminder.entity_id)
    if reminder.state != Reminder.State.TO_SEND:
        raise InvalidTransition(reminder.state, "cancel")
    reminder.state = Reminder.State.CANCELLED
    reminder.save(update_fields=["state", "updated_at"])
    return reminder


# ---------- promises and plans (RG05) ----------

def _open_case(case: Case) -> Case:
    case = Case.objects.select_for_update().get(pk=case.pk)
    if case.status not in (Case.Status.ACTIVE, Case.Status.PROMISED):
        raise InvalidTransition(case.status, "promise")
    return case


@transaction.atomic
def promise(*, actor, case: Case, amount, due_on: dt.date, note: str = "", plan_ref: str = "") -> Promise:
    ensure_perm(actor, P.MANAGE, entity_id=case.entity_id)
    case = _open_case(case)
    amount = _money(amount)
    if amount > case.overdue:
        raise _invalid("amount", _("The promise exceeds the overdue amount."))
    if due_on < timezone.localdate():
        raise _invalid("due_on", _("The promised date is in the past."))
    already = sum((p.amount for p in case.promises.filter(state=Promise.State.OPEN)), ZERO)
    p = Promise.objects.create(entity_id=case.entity_id, case=case, amount=amount, due_on=due_on,
                               baseline_overdue=case.overdue - already, plan_ref=plan_ref, note=note.strip(),
                               created_by=actor, updated_by=actor)
    case.status = Case.Status.PROMISED
    case.save(update_fields=["status", "updated_at"])
    case.reminders.filter(state=Reminder.State.TO_SEND).update(state=Reminder.State.CANCELLED)
    audit.log(actor=actor, action="collections.promise", obj=case, entity_id=case.entity_id,
              data={"amount": str(amount), "due_on": due_on.isoformat()})
    return p


@transaction.atomic
def payment_plan(*, actor, case: Case, installments: int, first_due: dt.date, note: str = "") -> list[Promise]:
    """F06 — the overdue amount split into monthly instalments (one promise each)."""
    if not 2 <= installments <= 36:
        raise _invalid("installments", _("Between 2 and 36 instalments."))
    case = _open_case(case)
    total = case.overdue - sum((p.amount for p in case.promises.filter(state=Promise.State.OPEN)), ZERO)
    if total <= 0:
        raise _invalid("installments", _("Nothing left to schedule."))
    share = (total / installments).quantize(Decimal("0.01"), ROUND_HALF_UP)
    ref = f"PLAN-{timezone.now():%Y%m%d%H%M%S}"
    out = []
    for n in range(installments):
        amount = share if n < installments - 1 else total - share * (installments - 1)
        due = _add_months(first_due, n)
        out.append(promise(actor=actor, case=case, amount=amount, due_on=due, note=note, plan_ref=ref))
    return out


def _add_months(d: dt.date, months: int) -> dt.date:
    import calendar

    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    return d.replace(year=year, month=month, day=min(d.day, calendar.monthrange(year, month)[1]))


def cancel_promise(*, actor, promise_obj: Promise) -> Promise:
    ensure_perm(actor, P.MANAGE, entity_id=promise_obj.entity_id)
    if promise_obj.state != Promise.State.OPEN:
        raise InvalidTransition(promise_obj.state, "cancel")
    promise_obj.state = Promise.State.CANCELLED
    promise_obj.save(update_fields=["state", "updated_at"])
    case = promise_obj.case
    if case.status == Case.Status.PROMISED and not case.promises.filter(state=Promise.State.OPEN).exists():
        case.status = Case.Status.ACTIVE
        case.save(update_fields=["status", "updated_at"])
    return promise_obj


# ---------- disputes (RG04) ----------

@transaction.atomic
def open_dispute(*, actor, case: Case, amount, reason: str) -> Dispute:
    ensure_perm(actor, P.MANAGE, entity_id=case.entity_id)
    case = Case.objects.select_for_update().get(pk=case.pk)
    if case.status in (Case.Status.CLOSED, Case.Status.LEGAL):
        raise InvalidTransition(case.status, "dispute")
    if not reason.strip():
        raise _invalid("reason", _("Describe the dispute."))
    d = Dispute.objects.create(entity_id=case.entity_id, case=case, amount=_money(amount), reason=reason.strip(),
                               created_by=actor, updated_by=actor)
    case.status = Case.Status.DISPUTED
    case.save(update_fields=["status", "updated_at"])
    case.reminders.filter(state=Reminder.State.TO_SEND).update(state=Reminder.State.CANCELLED)
    audit.log(actor=actor, action="collections.dispute_opened", obj=case, entity_id=case.entity_id)
    return d


@transaction.atomic
def resolve_dispute(*, actor, dispute: Dispute, resolution: str) -> Dispute:
    ensure_perm(actor, P.MANAGE, entity_id=dispute.entity_id)
    if dispute.state != Dispute.State.OPEN:
        raise InvalidTransition(dispute.state, "resolve")
    if not resolution.strip():
        raise _invalid("resolution", _("Say how the dispute was settled (credit note, explanation…)."))
    dispute.state, dispute.resolution, dispute.resolved_at = Dispute.State.RESOLVED, resolution.strip(), timezone.now()
    dispute.save()
    case = dispute.case
    if case.status == Case.Status.DISPUTED and not case.disputes.filter(state=Dispute.State.OPEN).exists():
        case.status = (Case.Status.PROMISED if case.promises.filter(state=Promise.State.OPEN).exists()
                       else Case.Status.ACTIVE)
        case.save(update_fields=["status", "updated_at"])
    return dispute


# ---------- litigation, assignment, close (RG07) ----------

@transaction.atomic
def escalate(*, actor, case: Case, reason: str) -> Case:
    ensure_perm(actor, P.ESCALATE, entity_id=case.entity_id)
    case = Case.objects.select_for_update().get(pk=case.pk)
    if case.status in (Case.Status.CLOSED, Case.Status.LEGAL):
        raise InvalidTransition(case.status, "legal")
    if not reason.strip():
        raise _invalid("reason", _("Give the reason of the hand-over."))
    case.status, case.legal_reason = Case.Status.LEGAL, reason.strip()
    case.save(update_fields=["status", "legal_reason", "updated_at"])
    case.reminders.filter(state=Reminder.State.TO_SEND).update(state=Reminder.State.CANCELLED)
    audit.log(actor=actor, action="collections.escalated", obj=case, entity_id=case.entity_id)
    events.emit(events.ESCALATED, entity_id=case.entity_id, case_id=str(case.pk), partner_ref=case.partner_ref,
                partner_name=case.partner_name, overdue=str(case.overdue), reason=case.legal_reason)
    return case


def set_email(*, actor, case: Case, email: str) -> Case:
    """Reminder address of the customer for this case (empty = take the one in Contacts)."""
    ensure_perm(actor, P.MANAGE, entity_id=case.entity_id)
    email = email.strip()
    if email:
        try:
            validate_email(email)
        except ValidationError as exc:
            raise _invalid("email", _("Enter a valid email address.")) from exc
    case.email = email
    case.save(update_fields=["email", "updated_at"])
    return case


def assign(*, actor, case: Case, user) -> Case:
    ensure_perm(actor, P.MANAGE, entity_id=case.entity_id)
    case.assigned_to = user
    case.save(update_fields=["assigned_to", "updated_at"])
    return case


@transaction.atomic
def close_case(*, actor, case: Case, note: str) -> Case:
    """Manual close (debt written off in accounting, agreement outside the module)."""
    ensure_perm(actor, P.ESCALATE, entity_id=case.entity_id)
    case = Case.objects.select_for_update().get(pk=case.pk)
    if case.status == Case.Status.CLOSED:
        raise InvalidTransition(case.status, "close")
    if not note.strip():
        raise _invalid("note", _("Say why the case is closed."))
    case.status, case.closed_at, case.note = Case.Status.CLOSED, timezone.now(), note.strip()
    case.save()
    case.reminders.filter(state=Reminder.State.TO_SEND).update(state=Reminder.State.CANCELLED)
    case.promises.filter(state=Promise.State.OPEN).update(state=Promise.State.CANCELLED)
    audit.log(actor=actor, action="collections.closed", obj=case, entity_id=case.entity_id)
    events.emit(events.CASE_CLOSED, entity_id=case.entity_id, case_id=str(case.pk), partner_ref=case.partner_ref)
    return case


# ---------- scenarios ----------

def save_scenario(*, actor, entity_id: int, name: str, is_default: bool = False,
                  scenario: Scenario | None = None) -> Scenario:
    ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    if not name.strip():
        raise _invalid("name", _("Name the scenario."))
    sc = scenario or Scenario(entity_id=entity_id, created_by=actor)
    sc.name, sc.updated_by = name.strip(), actor
    sc.is_default = is_default or sc.is_default
    sc.save()
    if sc.is_default:
        Scenario.objects.filter(entity_id=entity_id, is_default=True).exclude(pk=sc.pk).update(is_default=False)
    return sc


def save_step(*, actor, scenario: Scenario, level: int, days_after_due: int, channel: str, subject: str, body: str,
              escalate: bool = False, step: Step | None = None) -> Step:
    ensure_perm(actor, P.ADMIN, entity_id=scenario.entity_id)
    if not 1 <= int(level) <= 20 or int(days_after_due) < 0:
        raise _invalid("level", _("Level from 1 to 20, delay of zero days or more."))
    if not subject.strip() or not body.strip():
        raise _invalid("body", _("Write the subject and the text."))
    if Step.objects.filter(scenario=scenario, level=level).exclude(pk=getattr(step, "pk", None)).exists():
        raise _invalid("level", _("This level already exists in the scenario."))
    prev = Step.objects.filter(scenario=scenario, level__lt=level).exclude(pk=getattr(step, "pk", None))
    if prev.filter(days_after_due__gt=days_after_due).exists():
        raise _invalid("days_after_due", _("A step cannot come before the previous one."))
    s = step or Step(entity_id=scenario.entity_id, scenario=scenario, created_by=actor)
    s.level, s.days_after_due, s.channel = int(level), int(days_after_due), channel
    s.subject, s.body, s.escalate, s.updated_by = subject.strip(), body.strip(), escalate, actor
    s.save()
    return s


def delete_step(*, actor, step: Step) -> None:
    ensure_perm(actor, P.ADMIN, entity_id=step.entity_id)
    step.delete()


# ---------- reports (R01, R02) ----------

BUCKETS = (("not_due", None, 0), ("d1_30", 1, 30), ("d31_60", 31, 60), ("d61_90", 61, 90), ("d90_plus", 91, None))


def aged_balance(entity_id: int, on: dt.date | None = None) -> dict:
    on = on or timezone.localdate()
    rows, totals = [], {k: ZERO for k, *_rest in BUCKETS}
    cases = {c.partner_ref: c for c in Case.objects.filter(entity_id=entity_id, status__in=Case.OPEN)}
    receivable = ZERO
    for ref, acc in interop.receivables(entity_id).items():
        row = {"partner_ref": ref, "partner_name": acc.partner_name, "balance": acc.balance,
               **{k: ZERO for k, *_rest in BUCKETS}}
        for item in acc.items:
            late = (on - item.due).days
            for key, lo, hi in BUCKETS:
                if (lo is None and late <= 0) or (lo is not None and late >= lo and (hi is None or late <= hi)):
                    row[key] += item.open
                    break
        if acc.balance == 0 and not acc.items:
            continue
        c = cases.get(ref)
        row["case_id"], row["case_status"] = (str(c.pk), c.status) if c else ("", "")
        for k, *_rest in BUCKETS:
            totals[k] += row[k]
        receivable += max(acc.balance, ZERO)
        rows.append(row)
    rows.sort(key=lambda r: -(r["balance"]))
    sales = interop.sales_last_days(entity_id, on)
    dso = (receivable / sales * 90).quantize(UNIT) if sales > 0 else None
    return {"date": on.isoformat(), "rows": rows, "totals": totals, "receivable": receivable, "dso": dso}
