"""Module 6 Audit and security — action journal (F01), sign-in journal (F02), retention purge (F04).

RG01 journals are append-only (enforced by omni.core.models.AuditLog); only `purge` deletes;
RG02 a reader sees the lines of the entities where they hold audit.view_log; lines without entity
     (installation-wide) are for installation administrators only;
RG03 sign-ins are shown for the members of the entity where the reader holds audit.view_logins.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
from collections.abc import Iterable, Mapping

from django.core.exceptions import ValidationError
from django.db.models import Q, QuerySet
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.models import AuditLog, Entity
from omni.core.permissions import PermissionDenied, ensure_perm
from omni.core.settings import get_setting

from . import permissions as P
from .models import LoginEvent

FILTERS = ("action", "object_type", "object_id", "actor")


def record_login(sender=None, *, request=None, username: str = "", user=None, outcome: str, **_kw) -> LoginEvent:
    """F02 — one line per sign-in attempt (receiver of omni.core.signals.login_attempt)."""
    meta = getattr(request, "META", {}) if request is not None else {}
    ip = (meta.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or meta.get("REMOTE_ADDR")) or None
    return LoginEvent.objects.create(user=user, username=(username or "")[:150], outcome=outcome, ip=ip,
                                     user_agent=str(meta.get("HTTP_USER_AGENT", ""))[:300])


def _parse_date(value: str | None, field: str) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError as e:
        raise ValidationError({field: [_("Invalid date.")]}) from e


def _period(qs: QuerySet, params: Mapping[str, str]) -> QuerySet:
    if start := _parse_date(params.get("from"), "from"):
        qs = qs.filter(at__date__gte=start)
    if end := _parse_date(params.get("to"), "to"):
        qs = qs.filter(at__date__lte=end)
    return qs


def actions(*, actor, entity_id: int | None, params: Mapping[str, str] | None = None) -> QuerySet:
    """F01 — journal lines visible to `actor`, filtered (RG02)."""
    params = params or {}
    qs = AuditLog.objects.select_related("actor", "entity")
    if entity_id:
        ensure_perm(actor, P.VIEW, entity_id=entity_id)
        qs = qs.filter(entity_id=entity_id)
    elif not actor.is_superuser:
        raise PermissionDenied(P.VIEW)
    for key in FILTERS:
        if value := params.get(key):
            qs = qs.filter(**({"actor_id": value} if key == "actor" else
                              {f"{key}__startswith" if key == "action" else key: value}))
    if q := params.get("q"):
        qs = qs.filter(Q(action__icontains=q) | Q(object_type__icontains=q) | Q(actor__username__icontains=q))
    return _period(qs, params)


def logins(*, actor, entity_id: int | None, params: Mapping[str, str] | None = None) -> QuerySet:
    """F02 — sign-in lines visible to `actor` (RG03)."""
    params = params or {}
    qs = LoginEvent.objects.select_related("user")
    if not actor.is_superuser:
        if not entity_id:
            raise PermissionDenied(P.LOGINS)
        ensure_perm(actor, P.LOGINS, entity_id=entity_id)
        from modules.users.services import members  # public interface of module 2 (requires)
        qs = qs.filter(user__in=members(entity_id))
    if outcome := params.get("outcome"):
        qs = qs.filter(outcome=outcome)
    if username := params.get("username"):
        qs = qs.filter(username__icontains=username)
    return _period(qs, params)


def to_csv(rows: Iterable[AuditLog]) -> str:
    """F01.2 — CSV export (UTF-8 with BOM for spreadsheet software)."""
    out = io.StringIO()
    out.write("\ufeff")
    w = csv.writer(out, delimiter=";")
    w.writerow(["at", "actor", "entity", "action", "object_type", "object_id", "data"])
    for r in rows:
        w.writerow([r.at.isoformat(), r.actor.get_username() if r.actor else "", r.entity.name if r.entity else "",
                    r.action, r.object_type, r.object_id, r.data])
    return out.getvalue()


def _days(key: str, entity_id: int | None = None) -> int:
    return int(get_setting("audit", key, entity=entity_id))


def purge(now: dt.datetime | None = None) -> tuple[int, int]:
    """F04 — delete lines older than P01 (per entity) and sign-ins older than P02."""
    now = now or timezone.now()
    deleted = 0
    for eid in Entity.objects.values_list("pk", flat=True):
        cutoff = now - dt.timedelta(days=_days("retention.days", eid))
        deleted += AuditLog.objects.filter(entity_id=eid, at__lt=cutoff)._purge()
    cutoff = now - dt.timedelta(days=_days("retention.days"))
    deleted += AuditLog.objects.filter(entity__isnull=True, at__lt=cutoff)._purge()
    login_cutoff = now - dt.timedelta(days=_days("logins.retention_days"))
    logins_deleted, _ = LoginEvent.objects.filter(at__lt=login_cutoff).delete()
    return deleted, logins_deleted
