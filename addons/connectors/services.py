"""Registry of the connectors, provider of an entity, journal of the calls."""
from __future__ import annotations

import datetime as dt
import logging
import os
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.permissions import accessible_entities, has_perm
from omni.core.settings import get_setting

from .models import ConnectorCall

logger = logging.getLogger("omni.connectors")
SECRET = re.compile(r"(?i)(key|secret|token|password|authorization|bearer)\s*[=:]\s*\S+")


class ProviderError(Exception):
    """A provider refused or could not be reached; the message is shown to the user (never a key)."""


class Provider:
    """A way to reach the outside service. `env` lists the variables it needs; `demo` needs none."""
    code = "demo"
    label = "Démonstration"
    env: tuple[str, ...] = ()
    demo = False

    def missing(self) -> list[str]:
        return [n for n in self.env if not os.environ.get(n)]

    def ping(self, entity_id: int) -> str:
        """A harmless call that proves the keys work; returns a short message."""
        return "Fournisseur de démonstration : rien ne sort du serveur." if self.demo else "Clés présentes."


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default or "")
    if not value:
        raise ProviderError(f"Clé manquante dans l'environnement du serveur : {name}.")
    return value


@dataclass
class Connector:
    name: str                 # the add-on that owns it
    label: str
    perm: str                 # who may see and test it
    providers: dict = field(default_factory=dict)   # code -> Provider instance
    href: str = ""            # its screen
    addon: str = ""           # the add-on whose setting chooses the provider (default: name)
    setting: str = "provider"

    @property
    def module(self) -> str:
        return self.addon or self.name

    def provider(self, entity_id: int) -> Provider:
        code = get_setting(self.module, self.setting, entity=entity_id)
        if code not in self.providers:
            raise ProviderError(f"Fournisseur inconnu : {code}.")
        return self.providers[code]


CONNECTORS: dict[str, Connector] = {}


def register(c: Connector) -> Connector:
    CONNECTORS[c.name] = c
    return c


def _clean(text: str, limit: int) -> str:
    return SECRET.sub(r"\1=***", str(text))[:limit]


@contextmanager
def call(name: str, entity_id: int | None, operation: str, *, provider: str = "", direction: str = "out"):
    """Note one exchange. `with call(...) as note: ...; note["detail"] = "..."`. Errors are noted and re-raised."""
    note = {"detail": ""}
    start = time.monotonic()
    try:
        yield note
    except Exception as e:
        ConnectorCall.objects.create(connector=name, provider=provider, entity_id=entity_id, direction=direction,
                                     operation=operation, status="error", error=_clean(e, 500),
                                     detail=_clean(note["detail"], 300),
                                     duration_ms=int((time.monotonic() - start) * 1000))
        raise
    ConnectorCall.objects.create(connector=name, provider=provider, entity_id=entity_id, direction=direction,
                                 operation=operation, status="ok", detail=_clean(note["detail"], 300),
                                 duration_ms=int((time.monotonic() - start) * 1000))


def _check(user, entity_id: int, c: Connector) -> None:
    if entity_id not in {e.pk for e in accessible_entities(user)}:
        raise ValidationError({"entity": "Entité inaccessible."})
    if not is_enabled(c.module, entity_id):
        raise ValidationError({"connector": "Add-on non installé pour cette entité."})
    if not (user.is_superuser or has_perm(user, c.perm, entity_id=entity_id)):
        from omni.core.permissions import PermissionDenied
        raise PermissionDenied("Accès refusé.")


def overview(user, entity_id: int) -> list[dict]:
    out = []
    for c in CONNECTORS.values():
        if not is_enabled(c.module, entity_id):
            continue
        if not (user.is_superuser or has_perm(user, c.perm, entity_id=entity_id)):
            continue
        try:
            p = c.provider(entity_id)
            code, label, missing, demo = p.code, p.label, p.missing(), p.demo
        except ProviderError:
            code, label, missing, demo = "", "?", [], False
        last = ConnectorCall.objects.filter(connector=c.name, entity_id=entity_id).first()
        errors = ConnectorCall.objects.filter(connector=c.name, entity_id=entity_id, status="error",
                                              at__gte=timezone.now() - dt.timedelta(days=1)).count()
        out.append({"name": c.name, "label": c.label, "href": c.href, "provider": code, "provider_label": label,
                    "demo": demo, "missing": missing, "providers": [
                        {"code": k, "label": v.label} for k, v in c.providers.items()],
                    "errors_24h": errors, "last": _row(last) if last else None})
    return out


def _row(c: ConnectorCall) -> dict:
    return {"id": c.pk, "at": c.at.isoformat(), "provider": c.provider, "direction": c.direction,
            "operation": c.operation, "status": c.status, "duration_ms": c.duration_ms, "detail": c.detail,
            "error": c.error}


def test(user, name: str, entity_id: int) -> dict:
    c = CONNECTORS.get(name)
    if c is None:
        raise ValidationError({"connector": "Connecteur inconnu."})
    _check(user, entity_id, c)
    p = c.provider(entity_id)
    if p.missing():
        raise ValidationError({"connector": "Clés manquantes : " + ", ".join(p.missing()) + "."})
    try:
        with call(name, entity_id, "test", provider=p.code) as note:
            msg = p.ping(entity_id)
            note["detail"] = msg
    except ProviderError as e:
        raise ValidationError({"connector": str(e)}) from None
    except Exception as e:      # network, HTTP error of the provider
        logger.warning("connector test %s failed: %s", name, e)
        raise ValidationError({"connector": f"Le service n'a pas répondu correctement : {_clean(e, 200)}"}) from None
    return {"ok": True, "message": msg}


def journal(user, name: str, entity_id: int, limit: int = 100) -> list[dict]:
    c = CONNECTORS.get(name)
    if c is None:
        raise ValidationError({"connector": "Connecteur inconnu."})
    _check(user, entity_id, c)
    return [_row(r) for r in ConnectorCall.objects.filter(connector=name, entity_id=entity_id)[:limit]]


def purge() -> int:
    """Drop the calls older than the setting P01 (default 90 days)."""
    days = get_setting("connectors", "log_days") or 90
    n, _ = ConnectorCall.objects.filter(at__lt=timezone.now() - dt.timedelta(days=int(days))).delete()
    return n
