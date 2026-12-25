"""Idempotent defaults (T11): a starter catalogue of common tests with adult reference ranges."""
from decimal import Decimal as D

from .models import LabTest

TESTS = [
    # code, name, section, specimen, unit, low, high, crit_low, crit_high, text, price, hours
    ("glu", "Glycémie à jeun", "biochemistry", "blood", "g/L", "0.70", "1.10", "0.40", "4.00", "", "2000", 4),
    ("crea", "Créatinine", "biochemistry", "blood", "mg/L", "6", "12", None, "100", "", "3000", 24),
    ("urea", "Urée", "biochemistry", "blood", "g/L", "0.15", "0.45", None, None, "", "2500", 24),
    ("hb", "Hémoglobine", "haematology", "blood", "g/dL", "12", "16", "7", "20", "", "2000", 4),
    ("nfs", "Numération formule sanguine", "haematology", "blood", "", None, None, None, None, "", "5000", 6),
    ("ge", "Goutte épaisse (paludisme)", "parasitology", "blood", "", None, None, None, None, "Négatif", "2000", 2),
    ("hiv", "Sérologie VIH", "serology", "blood", "", None, None, None, None, "Négatif", "3000", 24),
    ("ecbu", "ECBU", "microbiology", "urine", "", None, None, None, None, "Stérile", "6000", 72),
    ("kop", "Examen parasitologique des selles", "parasitology", "stool", "", None, None, None, None, "Négatif", "3000",
     24),
    ("crp", "Protéine C réactive", "biochemistry", "blood", "mg/L", "0", "6", None, None, "", "4000", 6),
]


def _d(v):
    return D(v) if v is not None else None


def install(entity) -> int:
    created = 0
    for i, (code, name, sec, spec, unit, lo, hi, clo, chi, txt, price, hours) in enumerate(TESTS):
        _, new = LabTest.objects.get_or_create(entity=entity, code=code, defaults={
            "name": name, "section": sec, "specimen": spec, "unit": unit, "ref_low": _d(lo), "ref_high": _d(hi),
            "critical_low": _d(clo), "critical_high": _d(chi), "ref_text": txt, "price": D(price),
            "turnaround_hours": hours, "order": i, "is_system": True})
        created += new
    return created
