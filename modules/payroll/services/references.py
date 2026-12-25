"""SD01–SD03 — dated values (RG02, RG05), formula checks (RG03, RG04), values to verify (C05, C06)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from omni.core import audit

from .. import formula
from .. import permissions as perms
from ..models import Base, Constant, ConstantValue, PayItem, PayItemVersion, PayPeriod, Scale, ScaleVersion
from .common import require

EXPRESSIONS = ("base", "rate", "amount", "employer_rate", "employer_amount")


def _at(qs, on: dt.date):
    return qs.filter(valid_from__lte=on).filter(Q(valid_to__isnull=True) | Q(valid_to__gte=on)) \
        .order_by("-valid_from").first()


def version_at(item: PayItem, on: dt.date) -> PayItemVersion | None:
    return _at(item.versions.all(), on)


def constant_at(entity_id: int, code: str, on: dt.date) -> ConstantValue | None:
    return _at(ConstantValue.objects.filter(constant__entity_id=entity_id, constant__code=code), on)


def scale_at(entity_id: int, code: str, on: dt.date) -> ScaleVersion | None:
    return _at(ScaleVersion.objects.filter(scale__entity_id=entity_id, scale__code=code)
               .select_related("scale").prefetch_related("brackets"), on)


def apply_scale(version: ScaleVersion, x: Decimal) -> Decimal:
    """Progressive: sum of (part of x in each bracket) × rate. Threshold: amount of the bracket containing x."""
    brackets = list(version.brackets.all())
    if version.scale.mode == Scale.Mode.THRESHOLD:
        for b in brackets:
            if x >= b.lower and (b.upper is None or x <= b.upper):
                return b.amount
        return Decimal("0")
    total = Decimal("0")
    for b in brackets:
        if x > b.lower:
            top = x if b.upper is None else min(x, b.upper)
            total += (top - b.lower) * b.rate / 100
    return total


# ── Checks of a version before saving (RG02, RG03, RG04) ────────────────────────────────────
def check_version(item: PayItem, data: dict) -> None:
    errors: dict[str, list[str]] = {}
    codes_items = dict(PayItem.objects.filter(entity_id=item.entity_id).values_list("code", "order"))
    codes_bases = set(Base.objects.filter(entity_id=item.entity_id).values_list("code", flat=True))
    codes_consts = set(Constant.objects.filter(entity_id=item.entity_id).values_list("code", flat=True))
    codes_scales = set(Scale.objects.filter(entity_id=item.entity_id).values_list("code", flat=True))
    for field in EXPRESSIONS:
        text = (data.get(field) or "").strip()
        if not text:
            continue
        try:
            refs = formula.references(text)
        except formula.FormulaError as exc:
            errors.setdefault(field, []).append(str(exc))
            continue
        for fn, codes in refs.calls.items():
            for code in codes:
                known = {"base": codes_bases, "const": codes_consts, "bareme": codes_scales}.get(fn, codes_items)
                if code not in known:
                    errors.setdefault(field, []).append(f"{fn}(\"{code}\"): unknown code.")
                elif fn in ("rub", "rubp") and codes_items[code] >= item.order:          # RG03
                    errors.setdefault(field, []).append(
                        f"rub(\"{code}\") is computed after {item.code}: computation order.")
    for code in data.get("bases") or []:
        if code not in codes_bases:
            errors.setdefault("bases", []).append(f"Unknown base: {code}.")
    if errors:
        raise ValidationError(errors)


def _used_by_closed(item: PayItem, version: PayItemVersion) -> bool:
    closed = PayPeriod.objects.filter(entity_id=item.entity_id, status=PayPeriod.Status.CLOSED,
                                      ends_on__gte=version.valid_from)
    if version.valid_to:
        closed = closed.filter(starts_on__lte=version.valid_to)
    return closed.filter(payslips__lines__item=item).exists()


@transaction.atomic
def add_version(*, actor, item: PayItem, data: dict) -> PayItemVersion:
    """RG01, RG02 — a new dated version closes the previous one the day before; never a past closed period."""
    require(actor, perms.MANAGE_REFERENCE, item.entity_id)
    if item.is_system and actor is not None:
        raise ValidationError({"__all__": ["System item: only a new version of the pack can change it."]})
    check_version(item, data)
    start = data["valid_from"]
    last_closed = PayPeriod.objects.filter(entity_id=item.entity_id, status=PayPeriod.Status.CLOSED) \
        .order_by("-ends_on").values_list("ends_on", flat=True).first()
    if last_closed and start <= last_closed:
        raise ValidationError({"valid_from": ["A closed period cannot change: start after its end (RG13)."]})
    previous = item.versions.filter(valid_from__lt=start).order_by("-valid_from").first()
    if item.versions.filter(valid_from__gte=start).exists():
        raise ValidationError({"valid_from": ["A later version exists (RG02)."]})
    if previous and (previous.valid_to is None or previous.valid_to >= start):
        previous.valid_to = start - dt.timedelta(days=1)
        previous.save(update_fields=["valid_to"])
    v = PayItemVersion.objects.create(item=item, **{k: data.get(k) or "" for k in EXPRESSIONS},
                                      bases=data.get("bases") or [], valid_from=start, source=data.get("source", ""),
                                      account_debit=data.get("account_debit", ""),
                                      account_credit=data.get("account_credit", ""))
    audit.log(actor=actor, action="payroll.item_version", obj=item, data={"from": str(start)})
    return v


@transaction.atomic
def add_constant_value(*, actor, constant: Constant, value: Decimal, valid_from: dt.date, source: str) -> ConstantValue:
    """RG05 — dated value with its source; the previous one ends the day before."""
    require(actor, perms.MANAGE_REFERENCE, constant.entity_id)
    if not source.strip():
        raise ValidationError({"source": ["The legal source is mandatory (RG05)."]})
    if constant.values.filter(valid_from__gte=valid_from).exists():
        raise ValidationError({"valid_from": ["A later value exists (RG05)."]})
    previous = constant.values.order_by("-valid_from").first()
    if previous and (previous.valid_to is None or previous.valid_to >= valid_from):
        previous.valid_to = valid_from - dt.timedelta(days=1)
        previous.save(update_fields=["valid_to"])
    v = ConstantValue.objects.create(constant=constant, value=value, valid_from=valid_from, source=source)
    audit.log(actor=actor, action="payroll.constant_value", obj=constant, data={"value": str(value),
                                                                            "from": str(valid_from)})
    return v


def to_verify(entity_id: int) -> list[dict]:
    """C06 — values of the pack still marked « to be verified »."""
    out = [{"kind": "constant", "id": v.pk, "code": v.constant.code, "name": v.constant.name, "value": str(v.value),
            "valid_from": str(v.valid_from), "source": v.source}
           for v in ConstantValue.objects.filter(constant__entity_id=entity_id, verify=True).select_related("constant")]
    out += [{"kind": "scale", "id": v.pk, "code": v.scale.code, "name": v.scale.name, "value": "",
             "valid_from": str(v.valid_from), "source": v.source}
            for v in ScaleVersion.objects.filter(scale__entity_id=entity_id, verify=True).select_related("scale")]
    return out


def confirm(*, actor, entity_id: int, kind: str, pk: int) -> None:
    """Assistant step 4: the administrator confirms a value of the pack (traced)."""
    require(actor, perms.MANAGE_REFERENCE, entity_id)
    model = ConstantValue if kind == "constant" else ScaleVersion
    owner = "constant__entity_id" if kind == "constant" else "scale__entity_id"
    obj = model.objects.get(pk=pk, **{owner: entity_id})
    obj.verify = False
    obj.save(update_fields=["verify"])
    audit.log(actor=actor, action="payroll.value_confirmed", obj=obj.constant if kind == "constant" else obj.scale,
              data={"from": str(obj.valid_from), "at": timezone.now().isoformat()})


def missing_values(entity_id: int, on: dt.date) -> list[str]:
    """C05 — constants and scales used by the active items without a value on `on`."""
    period = PayPeriod.objects.filter(entity_id=entity_id).exclude(status=PayPeriod.Status.CLOSED).first()
    on = period.ends_on if period else on
    out = []
    for c in Constant.objects.filter(entity_id=entity_id, is_active=True):
        if constant_at(entity_id, c.code, on) is None:
            out.append(c.code)
    for s in Scale.objects.filter(entity_id=entity_id, is_active=True):
        if scale_at(entity_id, s.code, on) is None:
            out.append(s.code)
    return out
