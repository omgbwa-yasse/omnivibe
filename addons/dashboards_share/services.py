"""Secret read-only link to a dashboard; numbers computed with the rights of the link's creator."""

from __future__ import annotations

import datetime as dt
import hashlib
import secrets

from django.core.exceptions import ValidationError
from django.db.models import F
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied
from omni.core.settings import get_setting

from .models import Link

NAME = "dashboards_share"


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _can(user, dashboard) -> bool:
    return dashboard.owner_id == user.pk or user.is_superuser


def create(*, user, dashboard, days: int = 7, label: str = "") -> tuple[Link, str]:
    if not is_enabled(NAME, dashboard.entity_id) or not _can(user, dashboard):
        raise PermissionDenied(NAME)
    if dashboard.archived_at:
        raise ValidationError({"days": ["Tableau de bord archivé."]})
    top = int(get_setting(NAME, "max_days", entity=dashboard.entity_id) or 30)
    if not 1 <= int(days) <= top:
        raise ValidationError({"days": [f"Durée entre 1 et {top} jours."]})
    token = secrets.token_urlsafe(32)
    link = Link.objects.create(
        dashboard=dashboard,
        created_by=user,
        label=label.strip()[:120],
        token_hash=_hash(token),
        hint=token[-6:],
        expires_at=timezone.now() + dt.timedelta(days=int(days)),
    )
    return link, token


def revoke(*, user, link: Link) -> None:
    if not _can(user, link.dashboard):
        raise PermissionDenied(NAME)
    link.revoked_at = timezone.now()
    link.save(update_fields=["revoked_at"])


def resolve(token: str) -> Link | None:
    link = Link.objects.select_related("dashboard", "created_by").filter(token_hash=_hash(token or "")).first()
    if (
        link is None
        or link.revoked_at
        or link.expires_at <= timezone.now()
        or link.dashboard.archived_at
        or not is_enabled(NAME, link.dashboard.entity_id)
        or not link.created_by.is_active
    ):
        return None
    return link


def public(link: Link) -> dict:
    from modules.dashboards.services.render import render_dashboard

    Link.objects.filter(pk=link.pk).update(views=F("views") + 1, last_viewed_at=timezone.now())
    d = link.dashboard
    return {
        "name": d.name,
        "entity": d.entity.name,
        "generated_at": timezone.now().isoformat(),
        "expires_at": link.expires_at.isoformat(),
        "widgets": render_dashboard(d, link.created_by),
    }


def row(link: Link) -> dict:
    now = timezone.now()
    state = "revoked" if link.revoked_at else "expired" if link.expires_at <= now else "active"
    return {
        "id": link.pk,
        "label": link.label,
        "hint": link.hint,
        "state": state,
        "expires_at": link.expires_at.isoformat(),
        "views": link.views,
        "last_viewed_at": link.last_viewed_at.isoformat() if link.last_viewed_at else None,
        "created_at": link.created_at.isoformat(),
    }
