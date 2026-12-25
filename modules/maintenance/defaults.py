"""T11 — idempotent defaults: completes, never overwrites a customer's change (docs/03 § 3.10)."""
from __future__ import annotations

from omni.core.models import Entity

from .models import EquipmentType, FailureCause, FailureMode, Remedy

TYPES = [  # code, fr, en, prefix, criticality, meter unit
    ("machine", "Machine", "Machine", "MACH", "B", "h"),
    ("vehicle", "Véhicule", "Vehicle", "VEH", "B", "km"),
    ("installation", "Installation / bâtiment", "Installation / building", "INST", "B", ""),
    ("it", "Informatique", "IT equipment", "IT", "C", ""),
    ("tool", "Outillage", "Tooling", "OUT", "C", ""),
    ("safety", "Équipement de sécurité", "Safety equipment", "SECU", "A", ""),
]
MODES = [("no_start", "Ne démarre pas", "Fails to start"), ("spurious_stop", "Arrêt intempestif", "Spurious stop"),
         ("leak", "Fuite", "Leakage"), ("vibration", "Bruit ou vibration anormal", "Abnormal noise or vibration"),
         ("overheat", "Surchauffe", "Overheating"), ("breakage", "Rupture", "Breakage"),
         ("out_of_tolerance", "Hors tolérance", "Out of tolerance"), ("other", "Autre", "Other")]
CAUSES = [("wear", "Usure", "Wear"), ("design", "Défaut de conception", "Design fault"),
          ("misuse", "Mauvaise utilisation", "Misuse"), ("maintenance", "Défaut de maintenance", "Maintenance fault"),
          ("external", "Cause externe", "External cause"), ("unknown", "Inconnue", "Unknown")]
REMEDIES = [("replace", "Remplacement", "Replace"), ("repair", "Réparation", "Repair"),
            ("adjust", "Réglage", "Adjust"), ("clean", "Nettoyage", "Clean"), ("modify", "Modification", "Modify"),
            ("restart", "Remise en marche", "Restart")]


def _ensure(model, entity: Entity, code: str, fr: str, en: str, order: int, **extra) -> bool:
    obj, created = model.objects.get_or_create(entity=entity, code=code,
                                               defaults={"labels": {"fr": fr, "en": en}, "order": order, **extra})
    if not created:  # complete empty fields only
        changed = False
        for lang, text in (("fr", fr), ("en", en)):
            if not obj.labels.get(lang):
                obj.labels[lang], changed = text, True
        for k, v in extra.items():
            if v and not getattr(obj, k):
                setattr(obj, k, v)
                changed = True
        if changed:
            obj.save()
    return created


def install(entity: Entity) -> dict[str, int]:
    counts = {"types": 0, "failure_modes": 0, "failure_causes": 0, "remedies": 0}
    for i, (code, fr, en, prefix, crit, meter) in enumerate(TYPES):
        counts["types"] += _ensure(EquipmentType, entity, code, fr, en, i, prefix=prefix,
                                   default_criticality=crit, meter_unit=meter)
    for key, model, rows in (("failure_modes", FailureMode, MODES), ("failure_causes", FailureCause, CAUSES),
                             ("remedies", Remedy, REMEDIES)):
        for i, (code, fr, en) in enumerate(rows):
            counts[key] += _ensure(model, entity, code, fr, en, i)
    return counts
