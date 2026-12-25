"""F01 — reference data (types, jurisdictions, deadline rules) and the due-date computation of F06."""
from __future__ import annotations

import calendar
import datetime as dt

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm

from .. import permissions as perms
from ..models import Deadline, DeadlineRule, Jurisdiction, Kind, MatterType
from ._common import log, required

MAX_DAYS = 3650


def holidays(entity_id: int, start: dt.date, end: dt.date) -> set[dt.date]:
    """Public holidays of the entity when module 33 (Attendance) is installed; none otherwise."""
    if not apps.is_installed("modules.attendance"):
        return set()
    try:
        model = apps.get_model("omni_attendance", "Holiday")
    except LookupError:
        return set()
    return set(model.objects.filter(entity_id=entity_id, date__gte=start, date__lte=end)
               .values_list("date", flat=True))


def _add_months(day: dt.date, months: int) -> dt.date:
    month = day.month - 1 + months
    year, month = day.year + month // 12, month % 12 + 1
    return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def compute_due(entity_id: int, rule: DeadlineRule, start_on: dt.date) -> dt.date:
    """Due date of `rule` counted from `start_on`.

    Calendar days and months: the day of the trigger is not counted; a due date falling on a
    weekend or holiday moves to the next working day when the rule says so. Working days skip
    weekends and the entity's holidays.
    """
    span = 31 * rule.duration if rule.unit == DeadlineRule.Unit.MONTHS else 2 * rule.duration
    horizon = start_on + dt.timedelta(days=span + 60)
    off = holidays(entity_id, start_on, horizon)

    def working(d: dt.date) -> bool:
        return d.weekday() < 5 and d not in off

    if rule.unit == DeadlineRule.Unit.WORKING_DAYS:
        day, left = start_on, rule.duration
        while left:
            day += dt.timedelta(days=1)
            if working(day):
                left -= 1
        return day
    day = _add_months(start_on, rule.duration) if rule.unit == DeadlineRule.Unit.MONTHS \
        else start_on + dt.timedelta(days=rule.duration)
    while rule.extend_to_working_day and not working(day):
        day += dt.timedelta(days=1)
    return day


def _labels(labels) -> dict:
    if not isinstance(labels, dict) or not any(str(v).strip() for v in labels.values()):
        raise ValidationError({"labels": [_("Give a label.")]})
    return {k: str(v).strip() for k, v in labels.items() if str(v).strip()}


def _active(value) -> bool:
    return value not in (False, "false", "0", 0, "off")


@transaction.atomic
def save_type(*, actor, entity_id: int, code: str, labels: dict, prefix: str, kind: str = Kind.LITIGATION,
              review_days=None, is_active=True) -> MatterType:
    """Create or update a matter type by code. The prefix of a used type can still change (next numbers only)."""
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    code = required(code, "code", _("Give a code."))
    prefix = required(prefix, "prefix", _("Give a prefix.")).upper()
    if not prefix.isalnum() or len(prefix) > 6:
        raise ValidationError({"prefix": [_("Up to 6 letters or digits.")]})
    if kind not in Kind.values:
        raise ValidationError({"kind": [_("Unknown nature.")]})
    if review_days not in (None, "") and not 0 <= int(review_days) <= 730:
        raise ValidationError({"review_days": [_("Between 0 and 730 days.")]})
    t, created = MatterType.objects.get_or_create(entity_id=entity_id, code=code,
                                                  defaults={"labels": _labels(labels), "prefix": prefix})
    if not created and t.kind != kind and t.in_use():
        raise ValidationError({"kind": [_("The nature of a type already used cannot change.")]})
    t.labels, t.prefix, t.kind, t.is_active = _labels(labels), prefix, kind, _active(is_active)
    t.review_days = int(review_days) if review_days not in (None, "") else None
    t.save()
    log(t, actor, "legal.type_saved", code=code, created=created)
    return t


@transaction.atomic
def save_jurisdiction(*, actor, entity_id: int, code: str, labels: dict, is_active=True) -> Jurisdiction:
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    code = required(code, "code", _("Give a code."))
    j, created = Jurisdiction.objects.get_or_create(entity_id=entity_id, code=code,
                                                    defaults={"labels": _labels(labels)})
    j.labels, j.is_active = _labels(labels), _active(is_active)
    j.save()
    log(j, actor, "legal.jurisdiction_saved", code=code, created=created)
    return j


@transaction.atomic
def save_rule(*, actor, entity_id: int, code: str, labels: dict, duration, unit: str = DeadlineRule.Unit.DAYS,
              kind: str = Deadline.Kind.OTHER, trigger: str = "", extend_to_working_day=True,
              legal_basis: str = "", is_active=True) -> DeadlineRule:
    """F06 — a time limit of the entity's procedure (calendar, working days or months)."""
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    code = required(code, "code", _("Give a code."))
    try:
        duration = int(duration)
    except (TypeError, ValueError):
        raise ValidationError({"duration": [_("Enter a whole number.")]}) from None
    if not 1 <= duration <= (120 if unit == DeadlineRule.Unit.MONTHS else MAX_DAYS):
        raise ValidationError({"duration": [_("Out of range.")]})
    if unit not in DeadlineRule.Unit.values:
        raise ValidationError({"unit": [_("Unknown unit.")]})
    if kind not in Deadline.Kind.values:
        raise ValidationError({"kind": [_("Unknown nature.")]})
    r, created = DeadlineRule.objects.get_or_create(entity_id=entity_id, code=code,
                                                    defaults={"labels": _labels(labels), "duration": duration})
    r.labels, r.duration, r.unit, r.kind = _labels(labels), duration, unit, kind
    r.trigger, r.legal_basis = trigger.strip()[:120], legal_basis.strip()[:200]
    r.extend_to_working_day, r.is_active = _active(extend_to_working_day), _active(is_active)
    r.save()
    log(r, actor, "legal.rule_saved", code=code, created=created)
    return r
