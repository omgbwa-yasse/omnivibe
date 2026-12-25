"""Idempotent default reference data of module 31 (pattern T11, docs/03 §3.10).

Run at module activation, by the configuration assistant and by `manage.py hr_defaults`.
Rules: get_or_create on the code; never deletes, never overwrites a client's change; returns counters.
Country values come from `country_packs/<cc>/hr.py`; without a pack, a neutral minimum is installed.
"""
from __future__ import annotations

from collections import Counter

from django.db import transaction

from .models import (
    ChecklistTemplate,
    ChecklistTemplateItem,
    ContractType,
    DocumentRequirement,
    DocumentType,
    EmployeeType,
    ExitReason,
    JobFamily,
    NoticeRule,
    ProbationRule,
    SuspensionReason,
)
from .settings import pack_data

EMPLOYEE_TYPES = [("EMP", "Salarié"), ("INTERN", "Stagiaire"), ("APPRENTICE", "Apprenti"),
                  ("DAILY", "Journalier"), ("CONSULTANT", "Consultant")]
JOB_FAMILIES = [("ADM", "Administration"), ("FIN", "Finance"), ("TECH", "Technique"), ("SALES", "Commercial"),
                ("OPS", "Exploitation"), ("SUPPORT", "Services généraux")]
NEUTRAL_CONTRACT_TYPES = [("CDI", "Contrat à durée indéterminée", "permanent", None, None, False),
                          ("CDD", "Contrat à durée déterminée", "fixed_term", None, None, False)]
NEUTRAL_EXIT_REASONS = [("RESIGN", "Démission", True, False, False, True, False),
                        ("DISMISS", "Licenciement", True, True, True, False, True),
                        ("END_FT", "Fin de contrat à durée déterminée", False, False, False, True, False),
                        ("DEATH", "Décès", False, False, True, True, False)]


def _fill(obj, values: dict) -> bool:
    """Complete blank fields only (never overwrite the client's values)."""
    changed = [k for k, v in values.items() if getattr(obj, k) in (None, "") and v not in (None, "")]
    for k in changed:
        setattr(obj, k, values[k])
    if changed:
        obj.save(update_fields=changed)
    return bool(changed)


@transaction.atomic
def install(entity_id: int) -> dict[str, int]:
    """Create the missing defaults of the entity; returns {model: created}."""
    created: Counter[str] = Counter()
    data = pack_data(entity_id)

    def ref(model, code: str, name: str, order: int = 0, **extra):
        obj, new = model.objects.get_or_create(entity_id=entity_id, code=code,
                                               defaults={"name": name, "is_system": True, "order": order, **extra})
        if new:
            created[model.__name__] += 1
        else:
            _fill(obj, extra)
        return obj

    for i, (code, name) in enumerate(EMPLOYEE_TYPES):
        ref(EmployeeType, code, name, i)
    for i, (code, name) in enumerate(JOB_FAMILIES):
        ref(JobFamily, code, name, i)

    ctypes = {}
    for i, (code, name, kind, max_months, max_renewals, visa) in enumerate(
            getattr(data, "CONTRACT_TYPES", NEUTRAL_CONTRACT_TYPES)):
        ctypes[code] = ref(ContractType, code, name, i, kind=kind, max_duration_months=max_months,
                           max_renewals=max_renewals, requires_visa=visa)

    for ct_code, category, max_months, max_renewals in getattr(data, "PROBATION_RULES", []):
        if ct_code in ctypes:
            _, new = ProbationRule.objects.get_or_create(
                entity_id=entity_id, contract_type=ctypes[ct_code], category=category,
                defaults={"max_months": max_months, "max_renewals": max_renewals})
            created["ProbationRule"] += new

    for category, months, days in getattr(data, "NOTICE_RULES", []):
        _, new = NoticeRule.objects.get_or_create(entity_id=entity_id, category=category,
                                                  min_seniority_months=months, defaults={"notice_days": days})
        created["NoticeRule"] += new

    for i, (code, name, notice, motive, severance, protected_ok, dismissal) in enumerate(
            getattr(data, "EXIT_REASONS", NEUTRAL_EXIT_REASONS)):
        ref(ExitReason, code, name, i, requires_notice=notice, requires_motive=motive, severance_eligible=severance,
            allowed_when_protected=protected_ok, is_dismissal=dismissal)

    for i, (code, name, protected) in enumerate(getattr(data, "SUSPENSION_REASONS", [("SICK", "Maladie", False)])):
        ref(SuspensionReason, code, name, i, protected=protected)

    dtypes = {}
    for i, (code, name, expiry, confidential) in enumerate(getattr(data, "DOCUMENT_TYPES", [])):
        dtypes[code] = ref(DocumentType, code, name, i, has_expiry=expiry, confidential=confidential)

    if not DocumentRequirement.objects.filter(entity_id=entity_id).exists():   # never re-add removed rules
        etypes = {e.code: e for e in EmployeeType.objects.filter(entity_id=entity_id)}
        for dcode, ecode, ccode, foreign, minor, blocking in getattr(data, "DOCUMENT_REQUIREMENTS", []):
            if dcode in dtypes:
                DocumentRequirement.objects.create(
                    entity_id=entity_id, document_type=dtypes[dcode], employee_type=etypes.get(ecode),
                    contract_type=ctypes.get(ccode), foreigners_only=foreign, minors_only=minor, blocking=blocking)
                created["DocumentRequirement"] += 1

    for i, (code, name, kind, items) in enumerate(getattr(data, "CHECKLISTS", [])):
        tpl = ref(ChecklistTemplate, code, name, i, kind=kind)
        if not tpl.items.exists():
            for j, (icode, label, days) in enumerate(items):
                ChecklistTemplateItem.objects.create(template=tpl, code=icode, label=label, due_days=days, order=j)
                created["ChecklistTemplateItem"] += 1
    return {k: v for k, v in created.items() if v}
