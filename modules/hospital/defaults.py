"""Idempotent defaults (T11): standard wards of a clinic."""
from .models import Ward

WARDS = [("medicine", "Médecine", "ward"), ("surgery", "Chirurgie", "ward"), ("maternity", "Maternité", "ward"),
         ("pediatrics", "Pédiatrie", "ward"), ("emergency", "Urgences", "emergency"), ("icu", "Soins intensifs", "icu")]


def install(entity) -> int:
    created = 0
    for i, (code, name, kind) in enumerate(WARDS):
        _, new = Ward.objects.get_or_create(entity=entity, code=code,
                                            defaults={"name": name, "kind": kind, "order": i, "is_system": True})
        created += new
    return created + install_care(entity)


VACCINES = [  # Programme élargi de vaccination (PEV) : calendrier type, à adapter par pays.
    ("bcg", "BCG", "Tuberculose", [(1, 0, "Naissance")]),
    ("vpo", "VPO (polio oral)", "Poliomyélite", [(1, 0, "Naissance"), (2, 42, "6 semaines"), (3, 70, "10 semaines"),
                                                (4, 98, "14 semaines")]),
    ("penta", "Pentavalent (DTC-HepB-Hib)", "Diphtérie, tétanos, coqueluche, hépatite B, Hib",
     [(1, 42, "6 semaines"), (2, 70, "10 semaines"), (3, 98, "14 semaines")]),
    ("pcv", "Pneumocoque (PCV13)", "Pneumonies", [(1, 42, "6 semaines"), (2, 70, "10 semaines"),
                                                  (3, 98, "14 semaines")]),
    ("rota", "Rotavirus", "Diarrhées à rotavirus", [(1, 42, "6 semaines"), (2, 70, "10 semaines")]),
    ("vpi", "VPI (polio injectable)", "Poliomyélite", [(1, 98, "14 semaines")]),
    ("rr", "Rougeole-rubéole", "Rougeole, rubéole", [(1, 274, "9 mois"), (2, 456, "15 mois")]),
    ("vaa", "Fièvre jaune (VAA)", "Fièvre jaune", [(1, 274, "9 mois")]),
    ("hpv", "HPV", "Cancer du col de l'utérus", [(1, 3285, "9 ans")]),
    ("vat", "VAT (femme enceinte)", "Tétanos maternel et néonatal", []),
]
MODALITIES = [("radio", "Radiographie", 10000), ("echo", "Échographie", 15000), ("scanner", "Scanner", 60000),
              ("irm", "IRM", 120000), ("mammo", "Mammographie", 25000)]


def install_care(entity) -> int:
    from omni.vertical import seed

    from .models import ImagingModality, OperatingRoom, ScheduleDose, Vaccine
    n = seed(Vaccine, entity, [{"code": c, "name": nm, "disease": d} for c, nm, d, _ in VACCINES])
    for code, _, _, doses in VACCINES:
        vac = Vaccine.objects.get(entity=entity, code=code)
        for dose, age, label in doses:
            _, new = ScheduleDose.objects.get_or_create(entity=entity, vaccine=vac, dose_number=dose,
                                                        defaults={"age_days": age, "label": label})
            n += new
    n += seed(ImagingModality, entity, [{"code": c, "name": nm, "price": p} for c, nm, p in MODALITIES])
    n += seed(OperatingRoom, entity, [{"code": "bloc1", "name": "Salle 1"}, {"code": "bloc2", "name": "Salle 2"}])
    return n
