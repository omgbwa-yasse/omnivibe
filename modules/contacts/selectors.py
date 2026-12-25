"""Reads of contacts: visibility, search, duplicates, allowed actions (A02, A07, A08)."""
from __future__ import annotations

from django.db.models import Q, QuerySet

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Contact, normalize_name, phone_digits


def visible_contacts(user) -> QuerySet[Contact]:
    return filter_queryset(Contact.objects.select_related("company", "merged_into"), user, perms.VIEW)


def filter_contacts(qs: QuerySet[Contact], params) -> QuerySet[Contact]:
    """Filters of the list. Archived contacts are hidden unless `state=archived|all`."""
    if entity := params.get("entity"):
        qs = qs.filter(entity_id=entity)
    state = params.get("state", "active")
    if state == "active":
        qs = qs.filter(archived_at__isnull=True)
    elif state == "archived":
        qs = qs.filter(archived_at__isnull=False)
    if kind := params.get("kind"):
        qs = qs.filter(kind=kind)
    if company := params.get("company_id"):
        qs = qs.filter(company_id=company)
    if tag := params.get("tag"):
        qs = qs.filter(tags__icontains=f'"{tag}"')  # JSON list: portable on SQLite and PostgreSQL
    if q := (params.get("q") or params.get("name__icontains") or "").strip():
        digits = phone_digits(q)
        cond = Q(name__icontains=q) | Q(email__icontains=q) | Q(city__icontains=q)
        if normalized := normalize_name(q):
            cond |= Q(normalized_name__contains=normalized)
        if len(digits) >= 4:
            cond |= Q(phone_digits__contains=digits)
        qs = qs.filter(cond)
    if starts := (params.get("starts") or "").strip()[:1]:
        qs = qs.filter(name__istartswith=starts)
    ordering = params.get("ordering") or "name"
    allowed = {"name", "-name", "created_at", "-created_at", "city", "-city"}
    return qs.order_by(*[o for o in ordering.split(",") if o in allowed] or ["name"])


def find_duplicates(*, entity_id: int, name: str = "", email: str = "", phone: str = "",
                    exclude_id=None) -> list[Contact]:
    """A02 — Active contacts of the entity that look like the same third party."""
    cond = Q(pk__in=[])
    if normalized := normalize_name(name):
        cond |= Q(normalized_name=normalized)
    if email:
        cond |= Q(email__iexact=email.strip())
    if len(digits := phone_digits(phone)) >= 6:
        cond |= Q(phone_digits=digits)
    qs = Contact.objects.filter(cond, entity_id=entity_id, archived_at__isnull=True)
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return list(qs.order_by("name")[:10])


def can_see_personal(user, contact: Contact) -> bool:
    return contact.kind != Contact.Kind.PERSON or has_perm(user, perms.VIEW_PERSONAL, entity_id=contact.entity_id)


def allowed_actions(user, contact: Contact) -> list[str]:
    def can(p: str) -> bool:
        return has_perm(user, p, entity_id=contact.entity_id)

    rules = {
        "update": contact.is_active and can(perms.CHANGE),
        "archive": contact.is_active and can(perms.ARCHIVE),
        "restore": contact.state == Contact.State.ARCHIVED and can(perms.ARCHIVE),
        "merge": contact.is_active and can(perms.MERGE),
    }
    return [a for a, ok in rules.items() if ok]
