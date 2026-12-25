"""T11 — idempotent defaults of module 78: shift types and rotation cycles of the country pack (or neutral ones).
Fills blanks only, never overwrites a client change."""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from .models import CycleDay, RotationCycle, ShiftType
from .settings import pack_data

NEUTRAL_TYPES = [("J", "Journée", "08:00", "17:00", 60, "#2563eb", "work")]
NEUTRAL_CYCLES = [("5-2", "5 jours / 2 repos", ["J", "J", "J", "J", "J", "", ""])]


@transaction.atomic
def install(entity_id: int) -> dict:
    data = pack_data(entity_id)
    created = {"shift_types": 0, "cycles": 0}
    for code, name, start, end, brk, color, kind in getattr(data, "SHIFT_TYPES", None) or NEUTRAL_TYPES:
        _t, was = ShiftType.objects.get_or_create(
            entity_id=entity_id, code=code,
            defaults={"name": name, "starts_at": dt.time.fromisoformat(start), "ends_at": dt.time.fromisoformat(end),
                      "break_minutes": brk, "color": color, "kind": kind, "is_system": True})
        created["shift_types"] += int(was)
    types = {t.code: t for t in ShiftType.objects.filter(entity_id=entity_id)}
    today = timezone.localdate()
    monday = today - dt.timedelta(days=today.weekday())
    for code, name, days in getattr(data, "CYCLES", None) or NEUTRAL_CYCLES:
        if RotationCycle.objects.filter(entity_id=entity_id, code=code).exists():
            continue
        if any(d and d not in types for d in days):
            continue
        cycle = RotationCycle.objects.create(entity_id=entity_id, code=code, name=name, starts_on=monday,
                                             is_system=True)
        CycleDay.objects.bulk_create([CycleDay(cycle=cycle, index=i, shift_type=types.get(d) if d else None)
                                      for i, d in enumerate(days)])
        created["cycles"] += 1
    return {k: v for k, v in created.items() if v}
