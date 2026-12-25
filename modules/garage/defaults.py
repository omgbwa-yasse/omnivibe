"""Idempotent defaults of module 49 (T11): trades and rates, bays, a flat-rate catalogue, service plans and the
check-in and quality-control points of an independent workshop. Rates are examples in XAF, to adjust."""

from decimal import Decimal as D

from omni.vertical import seed

from .models import Bay, InspectionPoint, LabourRate, Operation, ServicePlan, ServicePlanItem

RATES = [
    ("meca", "Mécanique", "10000"),
    ("elec", "Électricité et diagnostic", "12000"),
    ("carro", "Carrosserie", "11000"),
    ("peint", "Peinture", "11000"),
]
BAYS = [
    ("pont1", "Pont élévateur 1", "lift"),
    ("pont2", "Pont élévateur 2", "lift"),
    ("fosse", "Fosse", "pit"),
    ("diag", "Poste diagnostic", "bench"),
]
OPS = [
    ("vidange", "Vidange moteur et filtre à huile", "meca", "0.8", 90),
    ("filtres", "Remplacement filtres air et habitacle", "meca", "0.5", 90),
    ("freins_av", "Plaquettes de frein avant", "meca", "1.2", 180),
    ("distribution", "Kit de distribution", "meca", "4.0", 365),
    ("diag", "Diagnostic électronique", "elec", "1.0", 0),
    ("batterie", "Remplacement batterie", "elec", "0.3", 365),
    ("clim", "Recharge climatisation", "elec", "1.0", 90),
    ("parallelisme", "Géométrie et parallélisme", "meca", "0.8", 30),
    ("revision", "Révision complète", "meca", "2.5", 180),
]
POINTS = [
    ("ci_carrosserie", "Carrosserie (rayures, chocs)", "checkin"),
    ("ci_vitrage", "Vitrage et rétroviseurs", "checkin"),
    ("ci_pneus", "Pneus et roue de secours", "checkin"),
    ("ci_interieur", "Intérieur et sièges", "checkin"),
    ("ci_papiers", "Carte grise et assurance à bord", "checkin"),
    ("qc_essai", "Essai routier", "qc"),
    ("qc_fuites", "Absence de fuites", "qc"),
    ("qc_voyants", "Aucun voyant allumé", "qc"),
    ("qc_serrage", "Serrage des roues au couple", "qc"),
    ("qc_proprete", "Propreté du véhicule", "qc"),
]


def install(entity) -> int:
    n = seed(LabourRate, entity, [{"code": c, "name": name, "hourly_rate": D(r)} for c, name, r in RATES])
    n += seed(Bay, entity, [{"code": c, "name": name, "kind": k} for c, name, k in BAYS])
    rates = {r.code: r for r in LabourRate.objects.filter(entity=entity)}
    n += seed(
        Operation,
        entity,
        [
            {"code": c, "name": name, "rate": rates[r], "standard_hours": D(h), "warranty_days": w}
            for c, name, r, h, w in OPS
        ],
    )
    n += seed(InspectionPoint, entity, [{"code": c, "name": name, "stage": st} for c, name, st in POINTS])
    n += seed(
        ServicePlan,
        entity,
        [
            {
                "code": "standard",
                "name": "Entretien standard (10 000 km ou 12 mois)",
                "interval_km": 10000,
                "interval_months": 12,
            },
            {"code": "severe", "name": "Usage sévère (5 000 km ou 6 mois)", "interval_km": 5000, "interval_months": 6},
        ],
    )
    ops = {o.code: o for o in Operation.objects.filter(entity=entity)}
    for plan in ServicePlan.objects.filter(entity=entity, code__in=("standard", "severe")):
        for code, every in (("vidange", 1), ("filtres", 1), ("revision", 2), ("distribution", 6)):
            _o, created = ServicePlanItem.objects.get_or_create(
                entity=entity, plan=plan, operation=ops[code], defaults={"every_n_services": every}
            )
            n += created
    return n
