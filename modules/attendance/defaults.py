"""T11 — idempotent defaults of module 33: absence types, accrual and overtime rules, a 40 h schedule, the
holidays of the year. Fills blanks only, never overwrites a client change."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import AbsenceType, AccrualRule, OvertimeRule, ScheduleSlot, WorkSchedule
from .services.schedule import generate_holidays
from .settings import pack_data

NEUTRAL_TYPES = [("CP", "Congé annuel payé", "#2563eb", "day", True, True, False, 0, 0, None, None, "", False, True,
                  False, False, False),
                 ("MAL", "Maladie", "#dc2626", "day", True, False, True, 2, 0, None, None, "", True, True, True,
                  True, False),
                 ("ANP", "Absence non payée", "#9ca3af", "day", False, False, False, 0, 0, None, None, "", False,
                  False, False, True, False)]
TYPE_FIELDS = ["color", "unit", "paid", "deducts_balance", "requires_attachment", "attachment_days", "notice_days",
               "max_per_request", "annual_cap", "sex", "confidential", "counts_as_service", "calendar_days",
               "requires_hr_approval", "protected"]


@transaction.atomic
def install(entity_id: int) -> dict:
    data = pack_data(entity_id)
    created = {"absence_types": 0, "accrual_rules": 0, "overtime_rules": 0, "schedules": 0, "holidays": 0}
    for i, row in enumerate(getattr(data, "ABSENCE_TYPES", None) or NEUTRAL_TYPES):
        code, name, *values = row
        t, was = AbsenceType.objects.get_or_create(entity_id=entity_id, code=code,
                                                   defaults={"name": name, "order": i, "is_system": True,
                                                             **dict(zip(TYPE_FIELDS, values, strict=True))})
        created["absence_types"] += int(was)
    for code, per_month, seniority, bonus, every, children, sex, max_age in getattr(data, "ACCRUAL_RULES", []) or []:
        t = AbsenceType.objects.filter(entity_id=entity_id, code=code).first()
        if t is None:
            continue
        _r, was = AccrualRule.objects.get_or_create(
            entity_id=entity_id, absence_type=t, days_per_month=Decimal(per_month), min_seniority_months=seniority,
            bonus_days=Decimal(bonus), bonus_every_years=every, min_children=children, sex=sex, max_age=max_age,
            defaults={"is_system": True})
        created["accrual_rules"] += int(was)
    for i, (code, name, kind, from_h) in enumerate(getattr(data, "OVERTIME_RULES", []) or []):
        _o, was = OvertimeRule.objects.get_or_create(entity_id=entity_id, code=code,
                                                     defaults={"name": name, "kind": kind, "order": i,
                                                               "from_weekly_hours": from_h, "is_system": True})
        created["overtime_rules"] += int(was)
    if not WorkSchedule.objects.filter(entity_id=entity_id).exists():
        s = WorkSchedule.objects.create(entity_id=entity_id, code="STD40", name="Standard 40 h (lun.–ven.)",
                                        is_default=True, is_system=True)
        for day in range(5):
            ScheduleSlot.objects.create(schedule=s, weekday=day, starts_at=dt.time(8), ends_at=dt.time(17),
                                        break_minutes=60)
        created["schedules"] = 1
    created["holidays"] = generate_holidays(entity_id, timezone.localdate().year)
    return {k: v for k, v in created.items() if v}
