"""Indicator registry (module 37 Tableaux de bord, docs/03-configuration.md).

Each module registers its indicators in its AppConfig.ready():

    register(Indicator(code="helpdesk.open_tickets", module="helpdesk", label=_("Open tickets"),
                       permission="helpdesk.report", compute=open_tickets))

`compute(*, entity_id, start, end)` returns a `Value`. It is an aggregate over the whole entity, so the
registry shows it only to holders of `permission` over the whole entity (RG01): an indicator never reveals
what the reader may not see. Module 37 never reads another module's tables; it only calls this registry.
"""
from __future__ import annotations

import datetime as dt
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal

logger = logging.getLogger("omni.indicators")

SHAPES = ("kpi", "trend", "bar", "line", "table")
PERIODS = ("today", "7d", "30d", "month", "quarter", "year")


@dataclass(frozen=True)
class Value:
    value: Decimal | int | float | None = None
    series: list[tuple[str, Decimal | int | float | None]] = field(default_factory=list)   # bar / line
    rows: list[dict] = field(default_factory=list)                                           # table


@dataclass(frozen=True)
class Indicator:
    code: str                                  # "<module>.<name>", unique
    module: str
    label: str
    permission: str
    compute: Callable[..., Value]
    unit: str = "count"                        # count, percent, hours, days, currency
    direction: str = "up"                      # up: more is better; down: less is better
    domain: str = "processes"                  # finances, customers, processes, people
    shapes: tuple[str, ...] = ("kpi", "trend")
    stock: bool = False                        # True: a level today (open tickets), the period is ignored and
    description: str = ""                      # trends/lines come from daily snapshots; False: a flow


class UnknownIndicator(KeyError):
    pass


_registry: dict[str, Indicator] = {}


def register(indicator: Indicator) -> None:
    bad = set(indicator.shapes) - set(SHAPES)
    if bad or indicator.direction not in ("up", "down"):
        raise ValueError(f"invalid indicator {indicator.code}: {bad or indicator.direction}")
    _registry[indicator.code] = indicator


def unregister(code: str) -> None:
    _registry.pop(code, None)


def get(code: str) -> Indicator:
    try:
        return _registry[code]
    except KeyError:
        raise UnknownIndicator(code) from None


def all_indicators() -> list[Indicator]:
    return sorted(_registry.values(), key=lambda i: (i.module, i.code))


def can_see(user, indicator: Indicator, entity_id: int) -> bool:
    from omni.core.permissions import has_perm
    return has_perm(user, indicator.permission, entity_id=entity_id)


def visible(user, entity_id: int) -> list[Indicator]:
    """F01 — the catalogue: indicators of installed modules that `user` may read in the entity."""
    return [i for i in all_indicators() if can_see(user, i, entity_id)]


def period_bounds(period: str, today: dt.date | None = None) -> tuple[dt.date, dt.date]:
    """Current period, ending today."""
    today = today or dt.date.today()
    if period == "today":
        return today, today
    if period == "7d":
        return today - dt.timedelta(days=6), today
    if period == "30d":
        return today - dt.timedelta(days=29), today
    if period == "month":
        return today.replace(day=1), today
    if period == "quarter":
        return today.replace(month=(today.month - 1) // 3 * 3 + 1, day=1), today
    if period == "year":
        return today.replace(month=1, day=1), today
    raise ValueError(period)


def compute(code: str, *, entity_id: int, period: str = "30d", user=None, today: dt.date | None = None) -> Value:
    """Value of an indicator. With a `user`, refuses (PermissionError) unless he may see it (RG01);
    `user=None` is the system (daily snapshots), whose results are only shown to authorised readers."""
    ind = get(code)
    if user is not None and not can_see(user, ind, entity_id):
        raise PermissionError(ind.permission)
    start, end = period_bounds(period, today)
    return ind.compute(entity_id=entity_id, start=start, end=end)
