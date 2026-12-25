"""Shared offline brick. A field app registers itself in APPS:

    register(OfflineApp(name="pos", perm="pos.operate", snapshot=fn(user, entity_id) -> dict,
                        handlers={"sale": fn(user, entity_id, data, occurred_at) -> dict}))

sync() applies the operations in the order received. Each one runs in its own transaction: a refusal does not
stop the others (the business rules decide), except a network-level failure which the phone retries. An id
already seen returns the stored answer, so an operation sent twice is applied once.
"""
from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from django.core.exceptions import PermissionDenied as DjangoDenied
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied, accessible_entities, has_perm
from omni.core.settings import get_setting

from .models import OfflineOperation


@dataclass
class OfflineApp:
    name: str
    perm: str | tuple[str, ...]      # one right, or any of several
    snapshot: Callable[[Any, int], dict]
    handlers: dict[str, Callable[..., dict]] = field(default_factory=dict)


APPS: dict[str, OfflineApp] = {}


def register(app: OfflineApp) -> None:
    APPS[app.name] = app


def _app(name: str) -> OfflineApp:
    if name not in APPS:
        raise ValidationError({"app": "Application hors ligne inconnue."})
    return APPS[name]


def _check(user, entity_id: int, app: OfflineApp) -> None:
    if not accessible_entities(user).filter(pk=entity_id).exists():
        raise PermissionDenied("Entité non accessible.")
    perms = (app.perm,) if isinstance(app.perm, str) else app.perm
    if not any(has_perm(user, p, entity_id=entity_id) for p in perms):
        raise PermissionDenied(perms[0])


def snapshot(user, name: str, entity_id: int) -> dict:
    app = _app(name)
    _check(user, entity_id, app)
    data = app.snapshot(user, entity_id)
    return {"app": name, "entity": entity_id, "taken_at": timezone.now().isoformat(), **data}


def _message(e: Exception) -> str:
    if isinstance(e, ValidationError):
        if hasattr(e, "error_dict"):
            return " ".join(f"{m}" for msgs in e.message_dict.values() for m in msgs)
        return " ".join(e.messages)
    return str(e) or e.__class__.__name__


def _answer(op: OfflineOperation) -> dict:
    return {"id": op.client_id, "status": op.status, "result": op.result, "error": op.error}


def apply_one(user, app: OfflineApp, entity_id: int, op: dict, device: str = "") -> dict:
    cid = str(op.get("id") or "").strip()[:64]
    if not cid:
        return {"id": "", "status": "refused", "result": {}, "error": "Opération sans numéro."}
    seen = OfflineOperation.objects.filter(client_id=cid).first()
    if seen:
        return {**_answer(seen), "duplicate": True}
    kind, data = str(op.get("kind") or ""), op.get("data") or {}
    at = parse_datetime(str(op.get("at") or "")) or timezone.now()
    if timezone.is_naive(at):
        at = timezone.make_aware(at)
    max_h = int(get_setting("offline", "max_age_hours", entity=entity_id) or 72)
    error, result = "", {}
    if kind not in app.handlers:
        error = "Type d'opération inconnu."
    elif at > timezone.now() + dt.timedelta(minutes=10):
        error = "Heure de l'opération dans le futur : vérifiez l'heure du téléphone."
    elif at < timezone.now() - dt.timedelta(hours=max_h):
        error = f"Opération trop ancienne (plus de {max_h} heures)."
    if not error:
        try:
            with transaction.atomic():
                result = app.handlers[kind](user, entity_id, data, at) or {}
        except (ValidationError, PermissionDenied, DjangoDenied, InvalidTransition,
                ValueError, KeyError, LookupError) as e:
            error = _message(e)
    try:
        row = OfflineOperation.objects.create(
            client_id=cid, app=app.name, kind=kind[:40], entity_id=entity_id, user=user, device=device[:80],
            occurred_at=at, data=data, status="refused" if error else "applied", result=result, error=error)
    except IntegrityError:          # the same id arrived at the same moment from another request
        return {**_answer(OfflineOperation.objects.get(client_id=cid)), "duplicate": True}
    return _answer(row)


def sync(user, name: str, entity_id: int, operations: list[dict], device: str = "") -> list[dict]:
    app = _app(name)
    _check(user, entity_id, app)
    return [apply_one(user, app, entity_id, op, device) for op in operations[:500]]


def journal(user, name: str, entity_id: int, limit: int = 50) -> list[dict]:
    app = _app(name)
    _check(user, entity_id, app)
    qs = OfflineOperation.objects.filter(app=name, entity_id=entity_id, user=user)[:limit]
    return [{**_answer(o), "kind": o.kind, "occurred_at": o.occurred_at, "received_at": o.received_at}
            for o in qs]
