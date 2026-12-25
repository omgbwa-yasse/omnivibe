"""Update of the sanctions lists into the AML pack's watchlists."""
from __future__ import annotations

import logging

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from country_packs.compliance_aml import services as aml
from country_packs.compliance_aml.models import Watchlist, WatchlistEntry
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.models import Entity
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import ListUpdate
from .parsers import PARSERS, ParseError
from .providers import PROVIDERS, SOURCES

NAME = "aml_sanctions_feed"
PERM = "compliance_aml.view_watchlist"
logger = logging.getLogger("omni.aml_sanctions_feed")
CONNECTOR = conn.Connector(name=NAME, label="Listes de sanctions (ONU, UE, OFAC)", perm=PERM, providers=PROVIDERS,
                           href="/sanctions-lists")


def lists_of(entity_id: int) -> list[str]:
    raw = str(get_setting(NAME, "lists", entity=entity_id) or "")
    return [c for c in (x.strip().lower() for x in raw.split(",")) if c in SOURCES]


def update(entity_id: int, code: str, *, actor=None) -> ListUpdate:
    """Download, read and replace one list. A failed download leaves the previous list in place."""
    p = CONNECTOR.provider(entity_id)
    try:
        with conn.call(NAME, entity_id, f"liste {code}", provider=p.code) as note:
            data, published = p.fetch(code)
            rows = {}
            for row in PARSERS[code](data):
                rows.setdefault(row["reference"] or row["name"], row)
            if not rows:
                raise ParseError("Liste vide : fichier inattendu, la liste précédente est gardée.")
            note["detail"] = f"{len(rows)} inscription(s)"
    except (ProviderError, ParseError) as e:
        return ListUpdate.objects.create(entity_id=entity_id, code=code, provider=p.code, status="error",
                                         error=str(e)[:300])
    except Exception as e:      # network
        logger.warning("sanctions list %s: %s", code, e)
        return ListUpdate.objects.create(entity_id=entity_id, code=code, provider=p.code, status="error",
                                         error="Téléchargement impossible : la liste précédente est gardée.")
    label, url = SOURCES[code]
    with transaction.atomic():
        wl, _ = Watchlist.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "name": label, "kind": "sanctions", "source": url.split("?")[0]})
        before = set(WatchlistEntry.objects.filter(watchlist=wl).values_list("reference", flat=True))
        WatchlistEntry.objects.filter(watchlist=wl).delete()
        WatchlistEntry.objects.bulk_create([
            WatchlistEntry(entity_id=entity_id, watchlist=wl, name=r["name"], normalized_name=aml.normalize(r["name"]),
                           aliases=r["aliases"], birth_date=r["birth_date"], country=r["country"][:2],
                           reference=(r["reference"] or "")[:100]) for r in rows.values()], batch_size=1000)
        after = {(r["reference"] or "")[:100] for r in rows.values()}
        wl.updated_on, wl.is_active = timezone.localdate(), True
        if p.demo:
            wl.name = f"{label} — démonstration"
        wl.save(update_fields=["updated_on", "is_active", "name"])
        u = ListUpdate.objects.create(entity_id=entity_id, code=code, provider=p.code, status="ok", entries=len(rows),
                                      added=len(after - before), removed=len(before - after),
                                      published=str(published)[:40])
        audit.log(actor=actor, action="aml.sanctions_list_updated", obj=wl, entity_id=entity_id,
                  data={"entries": len(rows), "added": u.added, "removed": u.removed})
    return u


def update_entity(entity_id: int, *, actor=None) -> list[ListUpdate]:
    return [update(entity_id, c, actor=actor) for c in lists_of(entity_id)]


def update_all() -> int:
    n = 0
    for e in Entity.objects.all():
        if is_enabled(NAME, e.pk):
            update_entity(e.pk)
            n += 1
    return n


def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, PERM, entity_id=entity_id)
    out = []
    for code in SOURCES:
        wl = Watchlist.objects.filter(entity_id=entity_id, code=code).first()
        last = ListUpdate.objects.filter(entity_id=entity_id, code=code).first()
        last_ok = ListUpdate.objects.filter(entity_id=entity_id, code=code, status="ok").first()
        out.append({"code": code, "label": SOURCES[code][0], "wanted": code in lists_of(entity_id),
                    "entries": wl.entries.count() if wl else 0, "active": bool(wl and wl.is_active),
                    "updated_on": wl.updated_on.isoformat() if wl and wl.updated_on else None,
                    "last": None if last is None else {
                        "at": last.at.isoformat(), "status": last.status, "error": last.error, "added": last.added,
                        "removed": last.removed, "entries": last.entries},
                    "last_ok_at": last_ok.at.isoformat() if last_ok else None})
    return {"provider": get_setting(NAME, "provider", entity=entity_id), "lists": out,
            "threshold": get_setting("compliance_aml", "screening.match_score", entity=entity_id)}


def run_update(actor, entity_id: int) -> list[ListUpdate]:
    ensure_perm(actor, "compliance_aml.manage_watchlist", entity_id=entity_id)
    if not lists_of(entity_id):
        raise ValidationError({"lists": "Aucune liste choisie dans les paramètres de l'add-on."})
    return update_entity(entity_id, actor=actor)


def screen(actor, entity_id: int, name: str) -> list[dict]:
    ensure_perm(actor, PERM, entity_id=entity_id)
    name = (name or "").strip()
    if len(name) < 3:
        raise ValidationError({"name": "Au moins 3 caractères."})
    return aml.screen_name(entity_id=entity_id, name=name, kinds=("sanctions",))[:20]


def register() -> None:
    conn.register(CONNECTOR)
