"""RG01 an unpaid invoice of the current period is reminded on each day of P01 after its date, once per level;
RG02 at P02 days the subscription is suspended (state « suspended »), once; RG03 paying the invoice reactivates a
subscription suspended for it, while its paid period is running; RG04 a reminder without address or phone is
recorded as failed, never retried twice the same level."""

from __future__ import annotations

import datetime as dt

from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.sales.models import SalesDocument
from modules.subscriptions.models import Subscription
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import Step

NAME = "subscriptions_dunning"
S = Subscription.State
OPEN = (SalesDocument.State.POSTED, SalesDocument.State.PARTIAL)


def _days(entity_id: int) -> list[int]:
    raw = str(get_setting(NAME, "reminder_days", entity=entity_id) or "")
    return sorted({int(x) for x in raw.replace(";", ",").split(",") if x.strip().isdigit()})


def text(sub: Subscription) -> str:
    inv = sub.last_invoice
    tpl = str(get_setting(NAME, "text", entity=sub.entity_id) or "")
    return tpl.format_map(
        {
            "name": sub.contact.name,
            "invoice": inv.number,
            "amount": f"{inv.balance:,.0f} {inv.currency}".replace(",", " "),
            "plan": sub.plan.name,
            "entity": sub.entity.name,
        }
    )


def _send(sub: Subscription, level: int) -> Step:
    channel = str(get_setting(NAME, "channel", entity=sub.entity_id) or "email")
    body, to, ok, error = text(sub), "", True, ""
    if channel == "sms" and is_enabled("notifications_sms_whatsapp", sub.entity_id):
        from addons.notifications_sms_whatsapp import services as sms

        to = sub.contact.phone or ""
        if to:
            m = sms.send(entity_id=sub.entity_id, phone=to, body=body, channel="sms", source=f"{NAME}:{sub.pk}")
            ok, error = m.status != "failed", getattr(m, "error", "")[:255]
    else:
        channel, to = "email", sub.contact.email or ""
        if to:
            try:
                send_mail(
                    subject=f"Facture {sub.last_invoice.number} impayée",
                    message=body,
                    from_email=None,
                    recipient_list=[to],
                )
            except Exception as e:  # noqa: BLE001 — SMTP failure is recorded, the run goes on
                ok, error = False, str(e)[:255]
    if not to:
        ok, error = False, "Ni e-mail ni téléphone sur la fiche du contact."
    return Step.objects.create(
        entity_id=sub.entity_id,
        subscription=sub,
        invoice=sub.last_invoice,
        kind=Step.Kind.REMINDER,
        level=level,
        channel=channel,
        sent_to=to,
        ok=ok,
        error=error,
    )


def unpaid(entity_id: int):
    return Subscription.objects.filter(
        entity_id=entity_id, state__in=[S.ACTIVE, S.TRIAL, S.SUSPENDED], last_invoice__state__in=OPEN
    ).select_related("contact", "plan", "last_invoice", "entity")


def run(entity_id: int, *, on: dt.date | None = None) -> dict:
    on = on or timezone.localdate()
    days, suspend = _days(entity_id), int(get_setting(NAME, "suspend_days", entity=entity_id) or 0)
    sent = suspended = 0
    for sub in unpaid(entity_id):
        late = (on - sub.last_invoice.date).days
        done = set(
            Step.objects.filter(invoice=sub.last_invoice, kind=Step.Kind.REMINDER).values_list("level", flat=True)
        )
        due = [i + 1 for i, d in enumerate(days) if d <= late and i + 1 not in done]
        if due and sub.state != S.SUSPENDED:
            try:
                with transaction.atomic():
                    _send(sub, max(due))
                    sent += 1
            except IntegrityError:
                pass
        if suspend and late >= suspend and sub.state in (S.ACTIVE, S.TRIAL):
            with transaction.atomic():
                sub.state = S.SUSPENDED
                sub.save(update_fields=["state", "updated_at"])
                Step.objects.get_or_create(
                    entity_id=entity_id, subscription=sub, invoice=sub.last_invoice, kind=Step.Kind.SUSPENSION, level=0
                )
                audit.log(
                    actor=None,
                    action="subscriptions_dunning.suspended",
                    obj=sub,
                    entity_id=entity_id,
                    data={"invoice": sub.last_invoice.number, "days": late},
                )
            suspended += 1
    return {"reminders": sent, "suspended": suspended}


def on_paid(event: str, payload: dict) -> None:
    if not is_enabled(NAME, payload.get("entity_id")):
        return
    for step in Step.objects.filter(invoice_id=payload.get("id"), kind=Step.Kind.SUSPENSION).select_related(
        "subscription"
    ):
        sub = step.subscription
        if sub.state == S.SUSPENDED and sub.current_period_end >= timezone.localdate():
            sub.state = S.ACTIVE
            sub.save(update_fields=["state", "updated_at"])
            Step.objects.get_or_create(
                entity_id=sub.entity_id,
                subscription=sub,
                invoice_id=step.invoice_id,
                kind=Step.Kind.REACTIVATION,
                level=0,
            )


def rows(entity_id: int) -> list[dict]:
    on = timezone.localdate()
    out = []
    for sub in unpaid(entity_id):
        inv = sub.last_invoice
        steps = list(Step.objects.filter(invoice=inv))
        out.append(
            {
                "id": sub.pk,
                "contact": sub.contact.name,
                "plan": sub.plan.name,
                "state": sub.state,
                "state_label": sub.get_state_display(),
                "invoice": inv.number,
                "date": inv.date.isoformat(),
                "balance": str(inv.balance),
                "late": (on - inv.date).days,
                "steps": [
                    {
                        "kind": s.get_kind_display(),
                        "level": s.level,
                        "ok": s.ok,
                        "error": s.error,
                        "at": s.at.isoformat(),
                        "to": s.sent_to,
                    }
                    for s in steps
                ],
            }
        )
    return sorted(out, key=lambda r: -r["late"])
