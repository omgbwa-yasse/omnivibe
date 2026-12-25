"""Module 2 Users and access — accounts (F01), permission catalogue (F02), rights (F03), effective rights (F04).

Rules:
RG01 a password follows P01 and Django's password validators;
RG02 an account is managed from an entity where it is a member (assignment or direct grant);
RG03 one only gives rights one holds in the entity (installation administrators excepted);
RG04 nobody changes their own account or rights here; only administrators touch an administrator;
RG05 a unit scope needs a position grant; a direct grant always names its entity.
"""
from __future__ import annotations

import datetime as dt

from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework.authtoken.models import Token

from omni.core import audit
from omni.core.models import Assignment, Grant, Position
from omni.core.permissions import PermissionDenied, ensure_perm, has_perm, permissions_in, scopes
from omni.events import bus

from . import permissions as P
from .settings import password_min_length

User = get_user_model()


def _emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))


def _invalid(field: str, msg: str) -> ValidationError:
    return ValidationError({field: [msg]})


# ---- F02 Permission catalogue ----------------------------------------------------------------

def catalog() -> list[dict]:
    """Every permission declared in the manifests of the loaded modules."""
    graph = django_settings.OMNI_GRAPH
    out = []
    for name in django_settings.OMNI_MODULES:
        m = graph.manifests[name]
        for obj, spec in ((m.permissions or {}).get("objects") or {}).items():
            actions = (spec or {}).get("actions") or {}
            items = actions.items() if isinstance(actions, dict) else ((a, "") for a in actions)
            for action, description in items:
                out.append({"permission": f"{name}.{action}", "module": name, "module_label": m.label,
                            "object": obj, "description": str(description or "")})
    out += _sector_catalog({p["module"] for p in out})
    return out + _backup_catalog({p["module"]: p["module_label"] for p in out})


SECTOR_RIGHTS = (("view", "Consulter les fiches"), ("manage", "Créer et modifier les fiches"),
                 ("operate", "Exécuter les actions métier"))


BACKUP_RIGHTS = (("backup", "Sauvegarder l'application"), ("restore", "Importer une sauvegarde"))


def _backup_catalog(labels: dict[str, str]) -> list[dict]:
    """Module 141 — every app with data of its own gets `<app>.backup` and `<app>.restore`."""
    from omni.backup import backupable  # noqa: PLC0415

    graph = django_settings.OMNI_GRAPH
    out = []
    for name in django_settings.OMNI_MODULES:
        m = graph.manifests[name]
        if m.is_core or not backupable(name):
            continue
        out += [{"permission": f"{name}.{verb}", "module": name, "module_label": labels.get(name, m.label),
                 "object": "backup", "description": text} for verb, text in BACKUP_RIGHTS]
    return out


def _sector_catalog(known: set[str]) -> list[dict]:
    """Sector apps (omni/sector.py) have no manifest objects: three rights each, view / manage / operate."""
    from django.apps import apps  # noqa: PLC0415

    from omni.sector import SECTOR  # noqa: PLC0415
    out = []
    for prefix, info in sorted(SECTOR.items()):
        if prefix in known:
            continue
        label = str(apps.get_app_config(info["app_label"]).verbose_name)
        out += [{"permission": f"{prefix}.{verb}", "module": prefix, "module_label": label, "object": prefix,
                 "description": text} for verb, text in SECTOR_RIGHTS]
    return out


def catalog_names() -> set[str]:
    return {p["permission"] for p in catalog()}


# ---- Membership ------------------------------------------------------------------------------

def members(entity_id: int) -> QuerySet:
    """Accounts that belong to the entity: any assignment (past, current or future) or direct grant."""
    via_positions = Assignment.objects.filter(position__unit__entity_id=entity_id).values("user_id")
    via_grants = Grant.objects.filter(entity_id=entity_id, user__isnull=False).values("user_id")
    return User.objects.filter(Q(pk__in=via_positions) | Q(pk__in=via_grants))


def visible_users(*, actor, entity_id: int, unassigned: bool = False) -> QuerySet:
    """F01.1 — accounts of the entity; administrators may also list accounts attached nowhere."""
    if unassigned:
        if not actor.is_superuser:
            raise PermissionDenied("omni.manage_entities")
        return User.objects.exclude(pk__in=Assignment.objects.values("user_id")).exclude(
            pk__in=Grant.objects.filter(user__isnull=False).values("user_id")).order_by("username")
    ensure_perm(actor, P.VIEW, entity_id=entity_id)
    return members(entity_id).order_by("first_name", "last_name", "username")


def _ensure_manage(actor, target, entity_id: int) -> None:
    ensure_perm(actor, P.ACCOUNTS, entity_id=entity_id)
    if target.pk == actor.pk:
        raise PermissionDenied("users.manage_self")                                         # RG04
    if target.is_superuser and not actor.is_superuser:
        raise PermissionDenied("users.manage_administrator")                                # RG04
    if not actor.is_superuser and not members(entity_id).filter(pk=target.pk).exists():
        raise PermissionDenied(P.ACCOUNTS)                                                  # RG02


def _check_password(password: str, entity_id: int, user=None) -> None:
    minimum = password_min_length(entity_id)
    if len(password) < minimum:
        raise _invalid("password", _("At least %(n)s characters.") % {"n": minimum})
    try:
        validate_password(password, user)
    except ValidationError as e:
        raise ValidationError({"password": e.messages}) from e


# ---- F01 Accounts ----------------------------------------------------------------------------

@transaction.atomic
def create_user(*, actor, entity_id: int, username: str, password: str, first_name: str = "",
                last_name: str = "", email: str = "", position: Position | None = None,
                starts_on: dt.date | None = None):
    """F01.2 — create an account, and assign it to a position of the entity at once (recommended:
    an account without assignment is visible to installation administrators only)."""
    ensure_perm(actor, P.ACCOUNTS, entity_id=entity_id)
    username = username.strip()
    if not username:
        raise _invalid("username", _("Required."))
    if User.objects.filter(username__iexact=username).exists():
        raise _invalid("username", _("This username is already taken."))
    if position is not None and position.unit.entity_id != entity_id:
        raise _invalid("position_id", _("The position belongs to another entity."))
    user = User(username=username, first_name=first_name.strip(), last_name=last_name.strip(),
                email=email.strip())
    _check_password(password, entity_id, user)
    user.set_password(password)
    user.full_clean(exclude=["password"])
    user.save()
    audit.log(actor=actor, action="user.created", obj=user, entity_id=entity_id, data={"username": username})
    if position is not None:
        from modules.organizations import services as org  # public interface of module 1 (requires)
        org.assign(actor=actor, position=position, user=user, starts_on=starts_on)
    _emit("user.created", user_id=user.pk, entity_id=entity_id)
    return user


@transaction.atomic
def deactivate_user(*, actor, user, entity_id: int):
    """F01.3 — the account can no longer sign in; its tokens are revoked at once."""
    _ensure_manage(actor, user, entity_id)
    user.is_active = False
    user.save(update_fields=["is_active"])
    Token.objects.filter(user=user).delete()
    audit.log(actor=actor, action="user.deactivated", obj=user, entity_id=entity_id)
    _emit("user.deactivated", user_id=user.pk, entity_id=entity_id)
    return user


@transaction.atomic
def reactivate_user(*, actor, user, entity_id: int):
    _ensure_manage(actor, user, entity_id)
    user.is_active = True
    user.save(update_fields=["is_active"])
    audit.log(actor=actor, action="user.reactivated", obj=user, entity_id=entity_id)
    _emit("user.reactivated", user_id=user.pk, entity_id=entity_id)
    return user


@transaction.atomic
def reset_password(*, actor, user, entity_id: int, password: str):
    """F01.4 — set a new password; open sessions (tokens) are revoked."""
    _ensure_manage(actor, user, entity_id)
    _check_password(password, entity_id, user)
    user.set_password(password)
    user.save(update_fields=["password"])
    Token.objects.filter(user=user).delete()
    audit.log(actor=actor, action="user.password_reset", obj=user, entity_id=entity_id)
    _emit("user.password_reset", user_id=user.pk, entity_id=entity_id)
    return user


@transaction.atomic
def update_profile(*, actor, user, entity_id: int, **fields):
    """F01.5 — names and email."""
    _ensure_manage(actor, user, entity_id)
    allowed = {"first_name", "last_name", "email"}
    before = {k: getattr(user, k) for k in fields if k in allowed}
    for k in before:
        setattr(user, k, str(fields[k] or "").strip())
    user.full_clean(exclude=["password"])
    user.save(update_fields=list(before) or None)
    changes = {k: [before[k], getattr(user, k)] for k in before if before[k] != getattr(user, k)}
    if changes:
        audit.log(actor=actor, action="user.updated", obj=user, entity_id=entity_id, data=changes)
    return user


# ---- F03 Rights ------------------------------------------------------------------------------

@transaction.atomic
def add_grant(*, actor, entity_id: int, permission: str, position: Position | None = None, user=None,
              scope: str = Grant.Scope.ENTITY, deny: bool = False, valid_from: dt.date | None = None,
              valid_until: dt.date | None = None) -> Grant:
    """F03.1 — give (or explicitly deny) a permission to a position or to a person."""
    ensure_perm(actor, P.GRANTS, entity_id=entity_id)
    if (position is None) == (user is None):
        raise _invalid("__all__", _("Choose a position or a person."))
    if permission not in catalog_names():
        raise _invalid("permission", _("Unknown permission."))
    if position is not None and position.unit.entity_id != entity_id:
        raise _invalid("position_id", _("The position belongs to another entity."))
    if user is not None:
        if scope != Grant.Scope.ENTITY:
            raise _invalid("scope", _("A unit scope needs a position."))                    # RG05
        if user.pk == actor.pk:
            raise PermissionDenied("users.manage_self")                                     # RG04
    if position is not None and not actor.is_superuser and Assignment.objects.filter(
            user=actor, position=position).exists():
        raise PermissionDenied("users.manage_self")                                         # RG04
    if not deny and not has_perm(actor, permission, entity_id=entity_id):
        raise PermissionDenied(permission)                                                  # RG03
    if valid_from and valid_until and valid_until < valid_from:
        raise _invalid("valid_until", _("The end date is before the start date."))
    if scope not in Grant.Scope.values:
        raise _invalid("scope", _("Unknown scope."))
    if Grant.objects.filter(position=position, user=user, entity=None if position else entity_id,
                            permission=permission, scope=scope, deny=deny).exists():
        raise _invalid("permission", _("This right is already given."))
    g = Grant.objects.create(position=position, user=user, entity_id=None if position else entity_id,
                             permission=permission, scope=scope, deny=deny, valid_from=valid_from,
                             valid_until=valid_until)
    audit.log(actor=actor, action="grant.added", obj=g, entity_id=entity_id,
              data={"permission": permission, "position": getattr(position, "pk", None),
                    "user": getattr(user, "pk", None), "scope": scope, "deny": deny})
    _emit("grant.added", grant_id=g.pk, entity_id=entity_id, permission=permission)
    return g


def grant_entity_id(g: Grant) -> int:
    if g.position is not None:
        return g.position.unit.entity_id
    assert g.entity_id is not None      # grant_position_xor_user_with_entity
    return g.entity_id


@transaction.atomic
def remove_grant(*, actor, grant: Grant) -> None:
    """F03.2 — withdraw a right (kept in the journal)."""
    entity_id = grant_entity_id(grant)
    ensure_perm(actor, P.GRANTS, entity_id=entity_id)
    if grant.user_id == actor.pk:
        raise PermissionDenied("users.manage_self")
    if not grant.deny and not has_perm(actor, grant.permission, entity_id=entity_id):
        raise PermissionDenied(grant.permission)                                            # RG03
    data = {"permission": grant.permission, "position": grant.position_id, "user": grant.user_id,
            "scope": grant.scope, "deny": grant.deny}
    audit.log(actor=actor, action="grant.removed", obj=grant, entity_id=entity_id, data=data)
    pk = grant.pk
    grant.delete()
    _emit("grant.removed", grant_id=pk, entity_id=entity_id, permission=data["permission"])


def grants(*, actor, entity_id: int) -> QuerySet:
    """F03.3 — rights given in the entity (positions and persons)."""
    ensure_perm(actor, P.VIEW, entity_id=entity_id)
    return Grant.objects.filter(Q(position__unit__entity_id=entity_id) | Q(entity_id=entity_id)).select_related(
        "position__unit", "user").order_by("permission")


# ---- F04 Effective rights --------------------------------------------------------------------

def effective(*, actor, user, entity_id: int) -> dict:
    """F04 — what `user` may do in the entity today, and why (positions held, direct grants)."""
    if actor.pk != user.pk:
        ensure_perm(actor, P.VIEW, entity_id=entity_id)
    names = sorted(catalog_names())
    held = set(permissions_in(user, entity_id, names))
    today = timezone.localdate()
    positions = (Assignment.objects.filter(user=user, position__unit__entity_id=entity_id, starts_on__lte=today)
                 .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).select_related("position__unit"))
    from .profiles import origin as profile_origin  # noqa: PLC0415 — profiles imports this module
    grants = list(Grant.objects.filter(Q(user=user, entity_id=entity_id)
                                       | Q(position_id__in=[a.position_id for a in positions]))
                  .select_related("position"))
    from_profile = profile_origin([g.pk for g in grants])
    sources: dict[str, list[dict]] = {}
    for g in grants:
        label = from_profile.get(g.pk) or ({"position": g.position.title} if g.position_id else {"individual": True})
        if label not in sources.setdefault(g.permission, []):
            sources[g.permission].append(label)
    rows = []
    for perm in names:
        ss = [s for s in scopes(user, perm) if s.entity_id == entity_id]
        if not ss and perm not in held:
            continue
        rows.append({"permission": perm, "allowed": perm in held,
                     "scopes": [{"unit_id": s.unit_id, "deny": s.deny} for s in ss],
                     "origins": sources.get(perm, [])})
    return {"user_id": user.pk, "entity_id": entity_id, "is_superuser": user.is_superuser,
            "positions": [{"id": a.position_id, "title": a.position.title, "unit": a.position.unit.name,
                           "kind": a.kind, "ends_on": a.ends_on.isoformat() if a.ends_on else None}
                          for a in positions],
            "permissions": rows}
