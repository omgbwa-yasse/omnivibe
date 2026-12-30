"""Add-ons switched on or off per association.

Two levels: the entity decides which add-ons exist at all (module 3, `Entity.enabled_modules`), then each
association keeps only those it needs (`Association.enabled_addons`). `None` means the association was never
configured: every add-on of the entity is on, except the political ones, reserved for political parties.
Switching an add-on off hides its records and refuses new ones; nothing is deleted.
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm

from .models import Association

M = "associations"
PARTY_ONLY = frozenset({"associations_party", "associations_party_forum"})


def catalogue() -> dict:
    """Installed add-ons of the module: {name: manifest}."""
    manifests = settings.OMNI_GRAPH.manifests
    return {n: manifests[n] for n in settings.OMNI_MODULES
            if manifests[n].kind == "addon" and manifests[n].parent == M}


def requires(name: str) -> list[str]:
    """Other association add-ons `name` needs."""
    known = catalogue()
    return [r for r in known[name].all_requires if r in known]


def _chosen(name: str, chosen, is_party: bool) -> bool:
    return (chosen is None or name in chosen) and (is_party or name not in PARTY_ONLY)


def addon_on(name: str, association: Association) -> bool:
    """The add-on is on for this association (and for its entity)."""
    return (name in catalogue() and is_enabled(name, association.entity_id)
            and _chosen(name, association.enabled_addons, association.type.is_party))


def off_ids(name: str) -> list[int]:
    """Associations where the add-on is off."""
    rows = Association.objects.values_list("pk", "enabled_addons", "type__is_party")
    return [pk for pk, chosen, is_party in rows if not _chosen(name, chosen, is_party)]


def describe(association: Association) -> list[dict]:
    is_party = association.type.is_party
    out = []
    for name, manifest in catalogue().items():
        blocked = ("entity" if not is_enabled(name, association.entity_id)
                   else "party" if name in PARTY_ONLY and not is_party else "")
        out.append({"name": name, "label": manifest.label, "enabled": addon_on(name, association),
                    "blocked": blocked, "requires": requires(name)})
    return out


@transaction.atomic
def set_addon(association: Association, name: str, enabled: bool, *, actor) -> Association:
    """Switch one add-on; what it needs is switched on with it, what others need stays on."""
    ensure_perm(actor, f"{M}.change_association", entity_id=association.entity_id)
    known = catalogue()
    if name not in known:
        raise ValidationError({"addon": [_("Unknown add-on.")]})
    association = Association.objects.select_for_update().get(pk=association.pk)
    before = {n for n in known if _chosen(n, association.enabled_addons, association.type.is_party)}
    after = set(before)
    if enabled:
        if name in PARTY_ONLY and not association.type.is_party:
            raise ValidationError({"addon": [_("This add-on is reserved for political parties.")]})
        wanted = [name, *requires(name)]
        if not all(is_enabled(n, association.entity_id) for n in wanted):
            raise ValidationError({"addon": [_("Switch this add-on on for the entity first.")]})
        after.update(wanted)
    else:
        users = sorted(n for n in after if name in requires(n))
        if users:
            raise ValidationError({"addon": [_("Switch off first: %(names)s") % {"names": ", ".join(users)}]})
        after.discard(name)
    if after != before:
        association.enabled_addons = sorted(after)
        association.save(update_fields=["enabled_addons", "updated_at"])
        audit.log(actor=actor, action="addons_changed", obj=association,
                  data={"changes": {"enabled_addons": [sorted(before), sorted(after)]}})
    return association


class AddonGate:
    """Hook of the kit (omni.vertical.PARENT_GATES): applies the switch to every record of the add-ons."""

    def filter(self, qs, module: str, path: str):
        if module not in catalogue():
            return qs
        off = off_ids(module)
        return qs.exclude(**{f"{path}__in": off}) if off else qs

    def check(self, association_id, module: str) -> None:
        if module not in catalogue() or association_id is None:
            return
        association = Association.objects.select_related("type").filter(pk=association_id).first()
        if association and not addon_on(module, association):
            raise ValidationError(_("This add-on is not enabled for this association."))
