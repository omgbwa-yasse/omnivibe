"""Statistics of /statistics sent by email (CSV or Excel) on a schedule, computed with the owner's rights."""

from __future__ import annotations

import datetime as dt
import logging
import re

from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied, accessible_entities, has_perm
from omni.core.settings import get_setting

from .models import Schedule

log = logging.getLogger(__name__)
NAME = "statistics_schedule"
EMAIL = re.compile(r"[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+")


def next_run(s: Schedule, after: dt.datetime | None = None) -> dt.datetime:
    now = timezone.localtime(after or timezone.now())
    at = now.replace(hour=s.hour, minute=0, second=0, microsecond=0)
    if s.frequency == Schedule.Frequency.DAILY:
        return at if at > now else at + dt.timedelta(days=1)
    if s.frequency == Schedule.Frequency.WEEKLY:
        at += dt.timedelta(days=(0 - at.weekday()) % 7)
        return at if at > now else at + dt.timedelta(days=7)
    first = at.replace(day=1)
    if first > now:
        return first
    return first.replace(year=first.year + first.month // 12, month=first.month % 12 + 1)


def _resolve(module: str, resource: str):
    from omni.statistics import _resolve as resolve

    return resolve(module, resource)


def _check(user, entity_id: int, module: str, resource: str):
    if not is_enabled(NAME, entity_id) or not accessible_entities(user).filter(pk=entity_id).exists():
        raise PermissionDenied(NAME)
    found = _resolve(module, resource)
    if found is None:
        raise ValidationError({"resource": ["Statistique inconnue."]})
    model, perms, hidden = found
    if not any(has_perm(user, p, entity_id=entity_id) for p in perms):
        raise PermissionDenied(perms[0])
    return found


def save(*, user, entity_id: int, schedule: Schedule | None = None, **d) -> Schedule:
    s = schedule or Schedule(entity_id=entity_id, owner=user)
    for k in ("name", "module", "resource", "params", "fmt", "frequency", "hour", "recipients", "is_active"):
        if k in d:
            setattr(s, k, d[k])
    errors = {}
    if not (s.name or "").strip():
        errors["name"] = ["Donnez un nom à l'envoi."]
    emails = EMAIL.findall(s.recipients or "")
    if not emails:
        errors["recipients"] = ["Indiquez au moins une adresse e-mail."]
    if s.fmt not in ("csv", "xlsx"):
        errors["fmt"] = ["Format CSV ou Excel."]
    if s.frequency not in Schedule.Frequency.values:
        errors["frequency"] = ["Fréquence inconnue."]
    if not 0 <= int(s.hour) <= 23:
        errors["hour"] = ["Heure entre 0 et 23."]
    if schedule is None and Schedule.objects.filter(owner=user, entity_id=entity_id).count() >= int(
        get_setting(NAME, "max_schedules", entity=entity_id) or 20
    ):
        errors["name"] = ["Nombre maximal d'envois programmés atteint."]
    if errors:
        raise ValidationError(errors)
    _check(user, entity_id, s.module, s.resource)
    s.recipients = ", ".join(dict.fromkeys(emails))
    s.next_run_at = next_run(s) if s.is_active else None
    s.save()
    return s


def build(s: Schedule) -> tuple[str, bytes, str]:
    from django.http import QueryDict

    from omni.statistics import _export, compute

    model, perms, hidden = _check(s.owner, s.entity_id, s.module, s.resource)
    q = QueryDict(mutable=True)
    for k, v in (s.params or {}).items():
        q[k] = str(v)
    result = compute(model, s.entity_id, q, user=s.owner, perms=perms, hidden=hidden)
    resp = _export(result, s.fmt, f"{s.module}-{s.resource}")
    stem = re.sub(r"[^\w-]+", "-", s.name)[:60]
    name = f"{stem}-{timezone.localdate():%Y-%m-%d}.{s.fmt}"
    return name, resp.content, resp["Content-Type"]


def send(s: Schedule) -> None:
    try:
        name, data, mime = build(s)
        mail = EmailMessage(
            subject=f"[Omni] {s.name}",
            body=(
                f"Bonjour,\n\nVoici la statistique « {s.name} » du {timezone.localdate():%d/%m/%Y}, "
                "en pièce jointe.\n\n"
                f"Envoi programmé par {s.owner.get_full_name() or s.owner.get_username()} dans Omni."
            ),
            to=[e.strip() for e in s.recipients.split(",") if e.strip()],
        )
        mail.attach(name, data, mime)
        mail.send()
        s.last_sent_at, s.last_error = timezone.now(), ""
    except Exception as exc:  # noqa: BLE001 - one failing schedule must not stop the others
        log.exception("statistics_schedule %s", s.pk)
        s.last_error = str(exc)[:300]
    s.next_run_at = next_run(s) if s.is_active else None
    s.save(update_fields=["last_sent_at", "last_error", "next_run_at"])


def run_due(now: dt.datetime | None = None) -> int:
    n = 0
    for s in Schedule.objects.filter(is_active=True, next_run_at__lte=now or timezone.now()).select_related("owner"):
        if is_enabled(NAME, s.entity_id):
            send(s)
            n += 1
    return n


def row(s: Schedule) -> dict:
    return {
        "id": s.pk,
        "name": s.name,
        "module": s.module,
        "resource": s.resource,
        "params": s.params,
        "fmt": s.fmt,
        "frequency": s.frequency,
        "frequency_label": s.get_frequency_display(),
        "hour": s.hour,
        "recipients": s.recipients,
        "is_active": s.is_active,
        "next_run_at": s.next_run_at.isoformat() if s.next_run_at else None,
        "last_sent_at": s.last_sent_at.isoformat() if s.last_sent_at else None,
        "last_error": s.last_error,
    }
