"""Add-on hr_org_chart: RG01 tree of active units; RG02 head position first (P02 keywords); RG03 current holders
only, interim flagged, vacant positions counted; RG04 headcount per branch; RG05 search marks matching people."""

from __future__ import annotations

from django.db.models import Prefetch, Q
from django.utils import timezone

from omni.core.models import Assignment, Position, Unit
from omni.core.settings import get_setting

NAME = "hr_org_chart"


def _is_head(title: str, words: list[str]) -> bool:
    t = title.lower()
    return any(t.startswith(w) for w in words)


def chart(entity_id: int, q: str = "") -> dict:
    today = timezone.localdate()
    words = [
        w.strip().lower()
        for w in str(get_setting(NAME, "head_keywords", entity=entity_id) or "").split(",")
        if w.strip()
    ]
    current = (
        Assignment.objects.filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today), starts_on__lte=today)
        .select_related("user")
        .order_by("starts_on")
    )
    positions = (
        Position.objects.filter(unit__entity_id=entity_id, is_active=True)
        .prefetch_related(Prefetch("assignments", queryset=current, to_attr="current"))
        .order_by("title")
    )
    q = q.strip().lower()
    by_unit: dict[int, list[dict]] = {}
    for p in positions:
        people = [
            {
                "id": a.user_id,
                "name": a.user.get_full_name() or a.user.get_username(),
                "interim": a.kind == "interim",
                "match": bool(q) and q in (a.user.get_full_name() or a.user.get_username()).lower(),
            }
            for a in p.current
        ]
        by_unit.setdefault(p.unit_id, []).append(
            {
                "id": p.pk,
                "title": p.title,
                "head": _is_head(p.title, words),
                "people": people,
                "match": bool(q) and q in p.title.lower(),
            }
        )
    units = list(Unit.objects.filter(entity_id=entity_id, is_active=True).order_by("name"))
    ids = {u.pk for u in units}

    def node(u: Unit) -> dict:
        pos = sorted(by_unit.get(u.pk, []), key=lambda p: (not p["head"], p["title"]))
        kids = [node(c) for c in units if c.parent_id == u.pk]
        own = sum(len(p["people"]) for p in pos)
        return {
            "id": u.pk,
            "name": u.name,
            "code": u.code,
            "positions": pos,
            "children": kids,
            "headcount": own + sum(k["headcount"] for k in kids),
            "vacant": sum(1 for p in pos if not p["people"]) + sum(k["vacant"] for k in kids),
            "match": any(p["match"] or any(x["match"] for x in p["people"]) for p in pos)
            or any(k["match"] for k in kids)
            or (bool(q) and q in u.name.lower()),
        }

    roots = [node(u) for u in units if u.parent_id not in ids]
    return {
        "roots": roots,
        "headcount": sum(r["headcount"] for r in roots),
        "vacant": sum(r["vacant"] for r in roots),
        "units": len(units),
    }
