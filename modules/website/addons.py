"""Add-ons switched on or off per site (same principle as modules/associations/addons.py).

Two levels: the entity decides which add-ons exist at all (module 3, `Entity.enabled_modules`), then each site keeps
only those it needs (`Site.enabled_addons`). `None` means the site was never configured: every add-on of the entity.
Switching an add-on off takes its blocks, its forms and its order messages off the site; the page keeps the blocks,
which come back with the add-on. The records already received (orders, bookings, payments) stay on their own screens.
"""

from __future__ import annotations

from collections import Counter

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm
from omni.vertical import BusinessRuleError

from . import blocks as B
from .models import Site

M = "website"


def catalogue() -> dict:
    """Installed add-ons of the module: {name: manifest}."""
    manifests = settings.OMNI_GRAPH.manifests
    return {
        n: manifests[n] for n in settings.OMNI_MODULES if manifests[n].kind == "addon" and manifests[n].parent == M
    }


def addon_on(name: str, site: Site) -> bool:
    """The add-on is on for this site (and for its entity)."""
    if not is_enabled(name, site.entity_id):
        return False
    return site.enabled_addons is None or name in site.enabled_addons or name not in catalogue()


def code_on(fn, site: Site) -> bool:
    """Same question for a handler registered by an add-on (blocks.ACTIONS, blocks.ORDER_HOOKS)."""
    package, _sep, rest = fn.__module__.partition(".")
    return package != "addons" or addon_on(rest.partition(".")[0], site)


def block_on(block: dict, site: Site) -> bool:
    bt = B.TYPES.get(block.get("type"))
    return bt is None or not bt.addon or addon_on(bt.addon, site)


def catalog(site: Site) -> list[dict]:
    """The block library of one site."""
    return [b for b in B.catalog() if not b["addon"] or addon_on(b["addon"], site)]


def check_new_blocks(site: Site, blocks, before=()) -> None:
    """RG04 — No new block of an add-on that is off; those already on the page stay, so the page can still be saved."""

    def off(rows) -> Counter:
        return Counter(b["type"] for b in rows or [] if isinstance(b, dict) and not block_on(b, site))

    if new := off(blocks) - off(before):
        raise BusinessRuleError(
            "RG04",
            _("Switch the add-on of these blocks on for this site first: %(names)s") % {"names": ", ".join(new)},
            "blocks",
        )


def describe(site: Site) -> list[dict]:
    return [
        {
            "name": name,
            "label": manifest.label,
            "enabled": addon_on(name, site),
            "blocked": "" if is_enabled(name, site.entity_id) else "entity",
        }
        for name, manifest in catalogue().items()
    ]


@transaction.atomic
def set_addon(site: Site, name: str, enabled: bool, *, actor) -> Site:
    ensure_perm(actor, f"{M}.change_site", entity_id=site.entity_id)
    known = catalogue()
    if name not in known:
        raise ValidationError({"addon": [_("Unknown add-on.")]})
    if enabled and not is_enabled(name, site.entity_id):
        raise ValidationError({"addon": [_("Switch this add-on on for the entity first.")]})
    site = Site.objects.select_for_update().get(pk=site.pk)
    before = set(known) if site.enabled_addons is None else set(site.enabled_addons)
    after = before | {name} if enabled else before - {name}
    if after != before:
        site.enabled_addons = sorted(after)
        site.save(update_fields=["enabled_addons", "updated_at"])
        audit.log(
            actor=actor,
            action="addons_changed",
            obj=site,
            data={"changes": {"enabled_addons": [sorted(before), sorted(after)]}},
        )
    return site
