"""F11 — dashboard as a PDF, and its scheduled sending by email (weekly on Monday, monthly on the 1st).

Values are computed with the owner's rights (RG01): a recipient never sees more than the owner does."""
from __future__ import annotations

import datetime as dt
import logging

from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit

from ..models import Dashboard
from .boards import _edit
from .render import render_dashboard

logger = logging.getLogger("omni.dashboards")
FREQUENCIES = ("", "weekly", "monthly")


def _fmt(v, unit) -> str:
    if v is None:
        return "—"
    s = f"{v:,.2f}".rstrip("0").rstrip(".").replace(",", " ")
    return f"{s} %" if unit == "percent" else f"{s} h" if unit == "hours" else s


def dashboard_pdf(dashboard: Dashboard, user, today: dt.date | None = None) -> bytes:
    from modules.documents.services import render_pdf

    today = today or timezone.localdate()
    lines = [_("Situation on %(d)s") % {"d": today.strftime("%d/%m/%Y")}, ""]
    for w in render_dashboard(dashboard, user, today):
        if w["status"] != "ok":
            lines.append(f"{w['label']} : —")
            continue
        lines.append(f"{w['label']} : {_fmt(w['value'], w['unit'])}"
                     + (f"   ({_('before')} : {_fmt(w['previous'], w['unit'])})" if w["previous"] is not None else ""))
        for label, value in (w["series"] or [])[:12]:
            lines.append(f"    {label} : {_fmt(value, w['unit'])}")
    return render_pdf(entity_id=dashboard.entity_id, body="\n".join(lines), title=dashboard.name)


def _emails(raw: str) -> list[str]:
    out = []
    for e in (x.strip() for x in raw.replace(";", ",").split(",")):
        if not e:
            continue
        try:
            validate_email(e)
        except ValidationError as exc:
            raise ValidationError({"report_recipients": [_("Invalid email: %(e)s") % {"e": e}]}) from exc
        out.append(e)
    return out


def set_schedule(*, actor, dashboard: Dashboard, frequency: str, recipients: str) -> Dashboard:
    _edit(actor, dashboard)
    if frequency not in FREQUENCIES:
        raise ValidationError({"report_frequency": [_("Unknown frequency.")]})
    emails = _emails(recipients)
    if frequency and not emails:
        raise ValidationError({"report_recipients": [_("Give at least one recipient.")]})
    dashboard.report_frequency, dashboard.report_recipients = frequency, ", ".join(emails)
    dashboard.save(update_fields=["report_frequency", "report_recipients", "updated_at"])
    audit.log(actor=actor, action="dashboards.report_scheduled", obj=dashboard, entity_id=dashboard.entity_id,
              data={"frequency": frequency, "recipients": len(emails)})
    return dashboard


def due(d: Dashboard, today: dt.date) -> bool:
    if d.report_last_sent == today:
        return False
    return (d.report_frequency == "weekly" and today.weekday() == 0) or \
        (d.report_frequency == "monthly" and today.day == 1)


def send_scheduled(today: dt.date | None = None) -> int:
    today = today or timezone.localdate()
    sent = 0
    for d in Dashboard.objects.filter(archived_at__isnull=True).exclude(report_frequency="").select_related("owner"):
        if not due(d, today):
            continue
        try:
            msg = EmailMessage(subject=f"{d.name} — {today.strftime('%d/%m/%Y')}",
                               body=_("Please find attached the dashboard “%(n)s”.") % {"n": d.name},
                               to=_emails(d.report_recipients))
            msg.attach(f"{d.name}.pdf", dashboard_pdf(d, d.owner, today), "application/pdf")
            msg.send()
        except Exception:  # noqa: BLE001 — one failure never stops the others; retried next period
            logger.exception("dashboard report %s failed", d.pk)
            continue
        Dashboard.objects.filter(pk=d.pk).update(report_last_sent=today)
        sent += 1
    return sent
