"""Omni permission engine (spec §13), checked on every API request.

A right answers: who (position via a dated assignment, or the user directly) × what
(`module.action`) × where (entity, or the position's unit) × when (validity dates).
Rules:
- rights add up across positions and assignments;
- an explicit deny always wins;
- superusers bypass the engine (installation administrators only).
"""
from __future__ import annotationsfrom contextlib import contextmanagerfrom contextvars import ContextVarfrom dataclasses import dataclassfrom django.contrib.auth.models import AbstractUser, AnonymousUserfrom django.db.models import Q, QuerySetfrom django.utils import timezonefrom .activation import disabled_entities, is_enabledfrom .models import Assignment, Entity, Grant# Rights lent for the time of one call: {(user id, permission, entity id)}. See `lend`.
_lent: ContextVar[frozenset] = ContextVar("omni_lent_rights", default=frozenset())


@contextmanager
def lend(user, permissions, *, entity_id: int):
    """Lend `permissions` to `user` in one entity, only inside the `with` block.

    For a module that has its own finer right (e.g. a member managing ONE association): it checks that right and
    the scope of the record itself, then calls the ordinary screens. Explicit denials still win.
    """
    token = _lent.set(_lent.get() | {(user.pk, p, entity_id) for p in permissions})
    try:
        yield
    finally:
        _lent.reset(token)


class PermissionDenied(Exception):
    """Raised by services; the API turns it into HTTP 403."""

    def __init__(self, permission: str):
        super().__init__(f"Permission required: {permission}")
        self.permission = permission


@dataclass(frozen=True)
class Scope:
    entity_id: int
    unit_id: int | None  # None = whole entity
    deny: bool


User = AbstractUser | AnonymousUser


def _active(q_prefix: str = "") -> Q:
    today = timezone.localdate()
    return (Q(**{f"{q_prefix}valid_from__isnull": True}) | Q(**{f"{q_prefix}valid_from__lte": today})) & (
        Q(**{f"{q_prefix}valid_until__isnull": True}) | Q(**{f"{q_prefix}valid_until__gte": today}))


def scopes(user: User, permission: str) -> list[Scope]:
    """Every scope in which `user` holds (or is denied) `permission` today."""
    if not user.is_authenticated:
        return []
    today = timezone.localdate()
    position_ids = list(
        Assignment.objects.filter(user_id=user.pk, starts_on__lte=today)
        .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
        .values_list("position_id", flat=True))
    grants = (Grant.objects.filter(_active(), permission=permission)
              .filter(Q(position_id__in=position_ids) | Q(user_id=user.pk))
              .select_related("position__unit"))
    out = []
    for g in grants:
        if g.position is not None:
            unit = g.position.unit
            out.append(Scope(unit.entity_id, unit.id if g.scope == Grant.Scope.UNIT else None, g.deny))
        elif g.entity_id is not None:  # guaranteed by the grant_position_xor_user_with_entity constraint
            out.append(Scope(g.entity_id, None, g.deny))
    return out


def has_perm(user: User, permission: str, *, entity_id: int, unit_id: int | None = None) -> bool:
    """True if `user` may do `permission` on an object of `entity_id` (assigned to `unit_id`)."""
    if not user.is_authenticated:
        return False
    if not is_enabled(permission.split(".")[0], entity_id):
        return False                      # module switched off for this entity (module 3)
    if user.is_superuser:
        return True
    allowed = (user.pk, permission, entity_id) in _lent.get()
    for s in scopes(user, permission):
        if s.entity_id != entity_id:
            continue
        covers = s.unit_id is None or s.unit_id == unit_id
        if s.deny and covers:
            return False
        allowed = allowed or covers
    return allowed


def ensure_perm(user: User, permission: str, *, entity_id: int, unit_id: int | None = None) -> None:
    if not has_perm(user, permission, entity_id=entity_id, unit_id=unit_id):
        raise PermissionDenied(permission)


def filter_queryset(qs: QuerySet, user: User, permission: str, *, unit_field: str | None = None) -> QuerySet:
    """Restrict `qs` (objects with `entity_id`) to what `user` may `permission`.

    With `unit_field`, unit-scoped grants only reach objects assigned to that unit.
    Entity-wide deny removes the entity; unit deny removes that unit.
    """
    if not user.is_authenticated:
        return qs.none()
    off = disabled_entities(permission.split(".")[0])
    if off:
        qs = qs.exclude(entity_id__in=off)
    if user.is_superuser:
        return qs
    allow, deny = Q(pk__in=[]), Q(pk__in=[])
    for s in scopes(user, permission):
        q = Q(entity_id=s.entity_id)
        if s.unit_id is not None:
            if unit_field is None:
                continue  # unit scope means nothing for an object without a unit
            q &= Q(**{unit_field: s.unit_id})
        if s.deny:
            deny |= q
        else:
            allow |= q
    return qs.filter(allow).exclude(deny)


def accessible_entities(user: User) -> QuerySet[Entity]:
    """Entities where the user holds at least one right (entity switcher, isolation)."""
    if not user.is_authenticated:
        return Entity.objects.none()
    if user.is_superuser:
        return Entity.objects.all()
    today = timezone.localdate()
    via_positions = (Assignment.objects.filter(user_id=user.pk, starts_on__lte=today)
                     .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
                     .values_list("position__unit__entity_id", flat=True))
    via_grants = Grant.objects.filter(_active(), user_id=user.pk, deny=False).values_list("entity_id", flat=True)
    lent = [entity_id for user_id, _p, entity_id in _lent.get() if user_id == user.pk]
    return Entity.objects.filter(Q(id__in=via_positions) | Q(id__in=via_grants) | Q(id__in=lent))


def permissions_in(user: User, entity_id: int, candidates: list[str]) -> list[str]:
    """Which of `candidates` the user holds somewhere in the entity (to show menus and buttons)."""
    candidates = [p for p in candidates if is_enabled(p.split(".")[0], entity_id)]
    if user.is_authenticated and user.is_superuser:
        return list(candidates)
    out = []
    for p in candidates:
        ss = [s for s in scopes(user, p) if s.entity_id == entity_id]
        if any(not s.deny for s in ss) and not any(s.deny and s.unit_id is None for s in ss):
            out.append(p)
    return out


def entity_members(entity_id: int):
    """Users holding an active assignment to a position of the entity (to assign work to them)."""
    from django.contrib.auth import get_user_model
    today = timezone.localdate()
    user_ids = (Assignment.objects.filter(position__unit__entity_id=entity_id, starts_on__lte=today)
                .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values("user_id"))
    return get_user_model().objects.filter(pk__in=user_ids, is_active=True).order_by("first_name", "username")
