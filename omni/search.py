"""Global search registry (module 122).

Each module registers one provider in its AppConfig.ready(): `register("contacts", provider)`.
A provider receives the user and the query and returns at most `limit` hits that the user is
allowed to see, built on the module's own visibility selectors. Masked fields (confidential
subject, private event, personal data) must never be searched: a match would reveal them.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import asdict, dataclass

logger = logging.getLogger("omni.search")


@dataclass(frozen=True)
class Hit:
    module: str
    type: str            # e.g. "mail", "contact"
    id: str
    title: str
    subtitle: str
    link: str            # path of the record in the web interface


Provider = Callable[..., list[Hit]]     # provider(user=…, query=…, limit=…) -> list[Hit]

_providers: dict[str, Provider] = {}


def register(module: str, provider: Provider) -> None:
    _providers[module] = provider


def _all() -> dict[str, Provider]:
    """Hand-written providers, then the generic ones of vertical and sector apps (omni/search_generic.py)."""
    from omni.search_generic import providers  # noqa: PLC0415 — the app registries fill when urls load
    return {**providers(), **_providers}


def modules() -> list[str]:
    return sorted(_all())


def search(*, user, query: str, limit: int = 5, only: str | None = None) -> dict[str, list[dict]]:
    """Results grouped by module. A failing provider is logged and skipped: search never breaks."""
    query = " ".join(query.split())
    if len(query) < 2:
        return {}
    out: dict[str, list[dict]] = {}
    every = _all()
    for module in sorted(every):
        if only and module != only:
            continue
        try:
            hits = every[module](user=user, query=query, limit=limit)
        except Exception:  # noqa: BLE001
            logger.exception("search provider %s failed", module)
            continue
        if hits:
            out[module] = [asdict(h) for h in hits[:limit]]
    return out
