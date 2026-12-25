"""F05 — Access profiles per application (Administrator, Manager, Reader, custom), given to positions.

Rules:
* RG06 — the three standard profiles of an app are generated from the rights its manifest declares;
  they can be edited, not deleted. Custom profiles can be added.
* RG07 — a profile holds only rights of its own application.
* RG03 / RG04 (module 2) apply: one gives only rights one holds, and never to one's own position.
* RG08 — a profile's rights live as ordinary grants (ProfileGrant): the permission engine is unchanged, and
  grants given by hand are never modified.
"""
from __future__ import annotations

import re

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import slugify
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.models import Assignment, Grant, Position
from omni.core.permissions import PermissionDenied, ensure_perm, has_perm

from . import permissions as P
from .models import AccessProfile, ProfileAssignment, ProfileGrant
from .services import catalog

ADMIN_WORDS = re.compile(r"(^|_)(admin|configure|config|settings|setup|parameters|manage_settings|backup|restore)($|_)")
READ_WORDS = re.compile(r"^(view|read|consult|list|see)(_|$)")
LEVELS = {
    AccessProfile.Level.ADMIN: ("Administrateur", "Toutes les actions de l'application, paramètres compris."),
    AccessProfile.Level.MANAGER: ("Gestionnaire",
                                  "Le travail courant : consulter, saisir, valider ; sans les paramètres."),
    AccessProfile.Level.READER: ("Lecteur", "Consulter seulement."),
}


def module_rights() -> dict[str, dict]:
    """{module: {"label", "rights": [{"permission", "description", "object"}]}} from the manifests."""
    out: dict[str, dict] = {}
    for p in catalog():
        m = out.setdefault(p["module"], {"label": p["module_label"], "rights": []})
        if p["permission"] not in {r["permission"] for r in m["rights"]}:
            m["rights"].append(p)
    return out


def standard_rights(level: str, rights: list[str]) -> list[str]:
    actions = {r: r.split(".", 1)[1] for r in rights}
    if level == AccessProfile.Level.ADMIN:
        return sorted(rights)
    if level == AccessProfile.Level.READER:
        read = [r for r, a in actions.items() if READ_WORDS.search(a)]
        return sorted(read or rights[:1])
    return sorted(r for r, a in actions.items() if not ADMIN_WORDS.search(a)) or sorted(rights)


def ensure_defaults(entity_id: int, modules: list[str] | None = None) -> None:
    """RG06 — create the missing standard profiles (never overwrite an edited one)."""
    catalogue = module_rights()
    existing = set(AccessProfile.objects.filter(entity_id=entity_id, is_system=True)
                   .values_list("module", "level"))
    new = []
    for module, info in catalogue.items():
        if modules is not None and module not in modules:
            continue
        rights = [r["permission"] for r in info["rights"]]
        for level, (label, description) in LEVELS.items():
            if (module, level) in existing:
                continue
            new.append(AccessProfile(entity_id=entity_id, module=module, code=level, label=label,
                                     description=description, level=level, is_system=True,
                                     permissions=standard_rights(level, rights)))
    AccessProfile.objects.bulk_create(new, ignore_conflicts=True)


def _check_rights(module: str, permissions: list[str]) -> list[str]:
    allowed = {r["permission"] for r in module_rights().get(module, {}).get("rights", [])}
    unknown = sorted(set(permissions) - allowed)
    if unknown:
        raise ValidationError({"permissions": [_("Not a right of this application: %(names)s")
                                               % {"names": ", ".join(unknown)}]})          # RG07
    return sorted(set(permissions))


def _may_give(actor, entity_id: int, permissions: list[str]) -> None:
    ensure_perm(actor, P.GRANTS, entity_id=entity_id)
    if actor.is_superuser:
        return
    for perm in permissions:
        if not has_perm(actor, perm, entity_id=entity_id):
            raise PermissionDenied(perm)                                                    # RG03


def _sync(assignment: ProfileAssignment) -> None:
    """RG08 — make the assignment's grants match the profile's rights."""
    wanted = set(assignment.profile.permissions)
    links = {pg.grant.permission: pg for pg in assignment.grants.select_related("grant")}
    for perm, link in links.items():
        if perm not in wanted or link.grant.scope != assignment.scope:
            link.grant.delete()                                    # cascades to the link
    have = {p for p, link in links.items() if p in wanted and link.grant.scope == assignment.scope}
    for perm in sorted(wanted - have):
        g = Grant.objects.create(position=assignment.position, permission=perm, scope=assignment.scope)
        ProfileGrant.objects.create(assignment=assignment, grant=g)


@transaction.atomic
def create_profile(*, actor, entity_id: int, module: str, label: str, permissions: list[str],
                   description: str = "") -> AccessProfile:
    if not label.strip():
        raise ValidationError({"label": [_("Give the profile a name.")]})
    if module not in module_rights():
        raise ValidationError({"module": [_("Unknown application.")]})
    perms = _check_rights(module, permissions)
    _may_give(actor, entity_id, perms)
    base = slugify(label)[:50] or "profil"
    code, n = base, 1
    while AccessProfile.objects.filter(entity_id=entity_id, module=module, code=code).exists():
        n += 1
        code = f"{base}-{n}"
    p = AccessProfile.objects.create(entity_id=entity_id, module=module, code=code, label=label.strip()[:120],
                                     description=description, permissions=perms)
    audit.log(actor=actor, action="access_profile.created", obj=p, data={"permissions": perms})
    return p


@transaction.atomic
def update_profile(*, actor, profile: AccessProfile, permissions: list[str] | None = None,
                   label: str | None = None, description: str | None = None) -> AccessProfile:
    before = list(profile.permissions)
    if permissions is not None:
        perms = _check_rights(profile.module, permissions)
        _may_give(actor, profile.entity_id, sorted(set(perms) ^ set(before)))      # what changes
        profile.permissions = perms
    else:
        ensure_perm(actor, P.GRANTS, entity_id=profile.entity_id)
    if label is not None and label.strip():
        profile.label = label.strip()[:120]
    if description is not None:
        profile.description = description
    profile.save()
    for a in profile.assignments.select_related("profile", "position"):
        _sync(a)
    audit.log(actor=actor, action="access_profile.updated", obj=profile,
              data={"before": before, "after": profile.permissions})
    return profile


@transaction.atomic
def delete_profile(*, actor, profile: AccessProfile) -> None:
    ensure_perm(actor, P.GRANTS, entity_id=profile.entity_id)
    if profile.is_system:
        raise ValidationError({"__all__": [_("A standard profile cannot be deleted; edit its rights instead.")]})
    if profile.assignments.exists():
        raise ValidationError({"__all__": [_("Remove the profile from its positions first.")]})
    audit.log(actor=actor, action="access_profile.deleted", obj=profile, data={"label": profile.label})
    profile.delete()


@transaction.atomic
def assign(*, actor, position: Position, profile: AccessProfile, scope: str = Grant.Scope.ENTITY
           ) -> ProfileAssignment:
    entity_id = position.unit.entity_id
    if profile.entity_id != entity_id:
        raise ValidationError({"profile": [_("The profile belongs to another entity.")]})
    if scope not in Grant.Scope.values:
        raise ValidationError({"scope": [_("Unknown scope.")]})
    if not actor.is_superuser and Assignment.objects.filter(user=actor, position=position).exists():
        raise PermissionDenied("users.manage_self")                                       # RG04
    _may_give(actor, entity_id, profile.permissions)
    # One profile per application and position: a new one replaces the previous one.
    for old in ProfileAssignment.objects.filter(position=position, profile__module=profile.module).exclude(
            profile=profile):
        old.delete()
    a, _created = ProfileAssignment.objects.update_or_create(position=position, profile=profile,
                                                             defaults={"scope": scope})
    _sync(a)
    audit.log(actor=actor, action="access_profile.assigned", obj=profile,
              data={"position": position.pk, "scope": scope})
    return a


@transaction.atomic
def unassign(*, actor, assignment: ProfileAssignment) -> None:
    position = assignment.position
    if not actor.is_superuser and Assignment.objects.filter(user=actor, position=position).exists():
        raise PermissionDenied("users.manage_self")                                       # RG04
    ensure_perm(actor, P.GRANTS, entity_id=position.unit.entity_id)
    audit.log(actor=actor, action="access_profile.unassigned", obj=assignment.profile,
              data={"position": position.pk})
    for link in assignment.grants.select_related("grant"):
        link.grant.delete()
    assignment.delete()


def origin(grant_ids: list[int]) -> dict[int, dict]:
    """{grant id: {"module", "profile"}} for the grants created by a profile (F04 shows where rights come from);
    the screens name the app in the reader's language."""
    rows = ProfileGrant.objects.filter(grant_id__in=grant_ids).select_related("assignment__profile")
    return {r.grant_id: {"module": r.assignment.profile.module, "profile": r.assignment.profile.label} for r in rows}
