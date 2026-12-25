"""Configuration checks "module configuré" (omni-module-builder §3.6, §8 "Contrôles").

Modules declare their checks with `@configuration_check`; the registry and the add-ons that
require a module *configured* read `status()`. Exposed by GET /api/v1/config/<module>/status.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from django.utils.functional import Promise


@dataclass(frozen=True)
class Check:
    module: str
    code: str
    blocking: bool
    message: str | Promise          # shown when the check fails
    label: str | Promise            # what is checked
    fix: str = ""                   # web path where the administrator corrects it
    test: Callable[[int], bool] = lambda entity_id: True


CHECKS: dict[str, dict[str, Check]] = {}


def configuration_check(*, module: str, code: str, blocking: bool, message, label, fix: str = ""):
    """Register `fn(entity_id) -> bool` as check `code` of `module`."""
    def deco(fn: Callable[[int], bool]):
        CHECKS.setdefault(module, {})[code] = Check(module, code, blocking, message, label, fix, fn)
        return fn
    return deco


@dataclass(frozen=True)
class CheckResult:
    code: str
    ok: bool
    blocking: bool
    label: str
    message: str
    fix: str


def status(module: str, entity_id: int) -> list[CheckResult]:
    return [CheckResult(c.code, bool(c.test(entity_id)), c.blocking, str(c.label), str(c.message), c.fix)
            for c in sorted(CHECKS.get(module, {}).values(), key=lambda c: c.code)]


def is_configured(module: str, entity_id: int) -> bool:
    """All blocking checks pass (non-blocking ones are reminders)."""
    return all(r.ok for r in status(module, entity_id) if r.blocking)
