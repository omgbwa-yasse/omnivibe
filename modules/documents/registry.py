"""Templates delivered by the modules. A module calls `define(...)` in its AppConfig.ready().

Module 121 is part of the core: any module may use it without declaring a business dependency.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TemplateSpec:
    code: str
    module: str
    name: str
    subject: str
    body: str
    fields: dict[str, str] = field(default_factory=dict)      # field → description (shown to the admin)
    sample: dict = field(default_factory=dict)                 # values used by the preview


_SPECS: dict[str, TemplateSpec] = {}


def define(code: str, *, module: str, name: str, subject: str, body: str, fields: dict[str, str] | None = None,
           sample: dict | None = None) -> TemplateSpec:
    spec = TemplateSpec(code, module, name, subject, body, fields or {}, sample or {})
    owner = _SPECS.get(code)
    if owner and owner.module != module:
        raise ValueError(f"template « {code} » is already defined by {owner.module}")
    _SPECS[code] = spec
    return spec


def spec(code: str) -> TemplateSpec:
    try:
        return _SPECS[code]
    except KeyError:
        raise LookupError(f"unknown template: {code}") from None


def all_specs() -> list[TemplateSpec]:
    return sorted(_SPECS.values(), key=lambda s: (s.module, s.code))
