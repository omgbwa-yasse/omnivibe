"""Public interface of module 78 for the other modules (32 Paie)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal


def payroll_inputs(employee_ids, start: dt.date, end: dt.date) -> dict[str, dict[str, Decimal]]:
    """Hours of locked rosters per employee: `shifts.night` (night work) and `shifts.on_call` (on-call)."""
    from .models import Roster, Shift
    from .services.rules import night_minutes
    out: dict[str, dict[str, Decimal]] = {}
    for s in Shift.objects.filter(employee_id__in=list(employee_ids), date__gte=start, date__lte=end,
                                  status=Shift.Status.PLANNED, roster__status=Roster.Status.LOCKED):
        row = out.setdefault(str(s.employee_id), {"shifts.night": Decimal("0"), "shifts.on_call": Decimal("0")})
        if s.kind == "on_call":
            row["shifts.on_call"] += Decimal(s.minutes) / 60
        else:
            row["shifts.night"] += Decimal(night_minutes(s.starts_at, s.ends_at, s.entity_id)) / 60
    return {k: {kk: vv.quantize(Decimal("0.01")) for kk, vv in v.items() if vv} for k, v in out.items()}
