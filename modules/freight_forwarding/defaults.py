"""Idempotent reference data of module 65 (T11): Incoterms 2020, document types, customs regimes with their
required documents, places. Never overwrites a customisation. Free-time tariffs and terminals are examples to
adapt (no legal value)."""

from omni.vertical import seed

from .models import CustomsRegime, DocumentType, Incoterm, Place

INCOTERMS = [
    # code, name, seller pays freight, seller pays insurance, sea only, risk transfer
    ("EXW", "Ex Works", False, False, False, "Marchandise mise à disposition chez le vendeur"),
    ("FCA", "Free Carrier", False, False, False, "Remise au premier transporteur"),
    ("CPT", "Carriage Paid To", True, False, False, "Remise au premier transporteur"),
    ("CIP", "Carriage and Insurance Paid To", True, True, False, "Remise au premier transporteur"),
    ("DAP", "Delivered At Place", True, False, False, "Lieu de destination, non déchargé"),
    ("DPU", "Delivered at Place Unloaded", True, False, False, "Lieu de destination, déchargé"),
    ("DDP", "Delivered Duty Paid", True, False, False, "Lieu de destination, dédouané"),
    ("FAS", "Free Alongside Ship", False, False, True, "Le long du navire au port de chargement"),
    ("FOB", "Free On Board", False, False, True, "À bord du navire au port de chargement"),
    ("CFR", "Cost and Freight", True, False, True, "À bord du navire au port de chargement"),
    ("CIF", "Cost, Insurance and Freight", True, True, True, "À bord du navire au port de chargement"),
]

DOCS = [
    ("bl", "Connaissement (B/L)"),
    ("awb", "Lettre de transport aérien (LTA)"),
    ("cmr", "Lettre de voiture CMR"),
    ("invoice", "Facture commerciale"),
    ("packing", "Liste de colisage"),
    ("origin", "Certificat d'origine"),
    ("insurance", "Certificat d'assurance"),
    ("inspection", "Attestation de vérification / inspection"),
    ("phyto", "Certificat phytosanitaire"),
]

REGIMES = [
    ("IM4", "Mise à la consommation", "import", ["bl", "invoice", "packing", "insurance"]),
    ("IM7", "Entrepôt sous douane", "import", ["bl", "invoice", "packing"]),
    ("EX1", "Exportation définitive", "export", ["invoice", "packing", "origin"]),
    ("T1", "Transit", "transit", ["bl", "invoice"]),
]


def install(entity) -> int:
    n = seed(
        Incoterm,
        entity,
        [
            {
                "code": c,
                "name": f"{c} — {nm}",
                "seller_pays_freight": f,
                "seller_pays_insurance": i,
                "sea_only": so,
                "risk_transfer": r,
                "order": k,
            }
            for k, (c, nm, f, i, so, r) in enumerate(INCOTERMS)
        ],
    )
    n += seed(DocumentType, entity, [{"code": c, "name": nm, "order": k} for k, (c, nm) in enumerate(DOCS)])
    n += seed(CustomsRegime, entity, [{"code": c, "name": nm, "direction": d} for c, nm, d, _ in REGIMES])
    eid = getattr(entity, "pk", entity)
    for c, _nm, _d, docs in REGIMES:
        reg = CustomsRegime.objects.get(entity_id=eid, code=c)
        if not reg.required_documents.exists():
            reg.required_documents.set(DocumentType.objects.filter(entity_id=eid, code__in=docs))
    n += seed(
        Place,
        entity,
        [
            {"code": "CMDLA", "name": "Douala (port)", "unlocode": "CMDLA", "country": "CM", "kind": "port"},
            {"code": "CMKBI", "name": "Kribi (port)", "unlocode": "CMKBI", "country": "CM", "kind": "port"},
            {"code": "CMDLA-AIR", "name": "Douala (aéroport)", "unlocode": "CMDLA", "country": "CM", "kind": "airport"},
            {"code": "CNSHA", "name": "Shanghai", "unlocode": "CNSHA", "country": "CN", "kind": "port"},
            {"code": "FRLEH", "name": "Le Havre", "unlocode": "FRLEH", "country": "FR", "kind": "port"},
        ],
    )
    return n
