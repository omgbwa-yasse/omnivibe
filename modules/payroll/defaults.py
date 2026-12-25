"""F20 — idempotent defaults (T11): load the payroll pack of the entity's country.

Created by code with `get_or_create`; a missing dated version is added; a customised client item is never
overwritten. Returns only the non-zero counters.
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal

from django.db import transaction

from .models import (
    Agency,
    Base,
    Constant,
    ConstantValue,
    DeclarationType,
    EmployerRegistration,
    PayItem,
    PayItemVersion,
    PayProfile,
    PayProfileItem,
    Scale,
    ScaleBracket,
    ScaleVersion,
)
from .settings import pack_data


@transaction.atomic
def install(entity_id: int) -> dict[str, int]:
    data = pack_data(entity_id)
    if data is None:
        return {}
    n: Counter = Counter()
    sys = {"is_system": True}

    agencies = {}
    for code, name in data.AGENCIES:
        agencies[code], c = Agency.objects.get_or_create(entity_id=entity_id, code=code, defaults={"name": name, **sys})
        n["agencies"] += c
    for code, name, ceiling in data.BASES:
        _o, c = Base.objects.get_or_create(entity_id=entity_id, code=code,
                                           defaults={"name": name, "ceiling_constant": ceiling, **sys})
        n["bases"] += c
    for code, name, unit, value, start, source, verify in data.CONSTANTS:
        const, c = Constant.objects.get_or_create(entity_id=entity_id, code=code,
                                                  defaults={"name": name, "unit": unit, **sys})
        n["constants"] += c
        _v, c = ConstantValue.objects.get_or_create(constant=const, valid_from=start, defaults={
            "value": Decimal(value), "source": source, "verify": verify})
        n["values"] += c
    for code, name, mode, start, source, verify, brackets in data.SCALES:
        scale, c = Scale.objects.get_or_create(entity_id=entity_id, code=code, defaults={"name": name, "mode": mode,
                                                                                          **sys})
        n["scales"] += c
        version, c = ScaleVersion.objects.get_or_create(scale=scale, valid_from=start, defaults={
            "source": source, "verify": verify})
        if c:
            ScaleBracket.objects.bulk_create(
                ScaleBracket(version=version, lower=Decimal(lo), upper=Decimal(up) if up else None,
                             rate=Decimal(rate), amount=Decimal(amount)) for lo, up, rate, amount in brackets)
            n["values"] += 1
    items = {}
    for code, name, kind, order, printable, agency, version in data.ITEMS:
        item, c = PayItem.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "name": name, "kind": kind, "order": order, "printable": printable,
            "agency": agencies.get(agency), **sys})
        items[code] = item
        n["items"] += c
        if not item.versions.exists():
            PayItemVersion.objects.create(item=item, valid_from=data.FROM, source="payroll_cm",
                                          bases=version.get("bases", []),
                                          **{k: v for k, v in version.items() if k != "bases"})
            n["versions"] += 1
    for code, (name, codes) in data.PROFILES.items():
        profile, c = PayProfile.objects.get_or_create(entity_id=entity_id, code=code, defaults={"name": name, **sys})
        n["profiles"] += c
        if c:
            PayProfileItem.objects.bulk_create(PayProfileItem(profile=profile, item=items[i]) for i in codes)
    for code, name, agency, periodicity, due, columns in data.DECLARATIONS:
        _d, c = DeclarationType.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "name": name, "agency": agencies.get(agency), "periodicity": periodicity, "due_day": due,
            "columns": columns, **sys})
        n["declarations"] += c
    _r, c = EmployerRegistration.objects.get_or_create(entity_id=entity_id)
    n["registration"] += c
    return {k: v for k, v in n.items() if v}
