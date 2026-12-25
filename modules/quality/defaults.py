"""T11 — idempotent defaults: completes, never overwrites (docs/03-configuration.md)."""
from __future__ import annotations

from django.db import transaction

from .models import NcCategory, Process, Severity

CATEGORIES = [("product", "Produit", "Product", Severity.MAJOR), ("service", "Service", "Service", Severity.MINOR),
              ("process", "Processus", "Process", Severity.MINOR),
              ("supplier", "Fournisseur", "Supplier", Severity.MINOR),
              ("safety", "Hygiène et sécurité", "Health and safety", Severity.MAJOR),
              ("environment", "Environnement", "Environment", Severity.MINOR),
              ("documentation", "Documentaire", "Documentation", Severity.MINOR),
              ("other", "Autre", "Other", Severity.MINOR)]
PROCESSES = [("P01", "Pilotage et stratégie", Process.Kind.MANAGEMENT),
             ("P02", "Amélioration continue", Process.Kind.MANAGEMENT),
             ("R01", "Relation client et vente", Process.Kind.REALISATION),
             ("R02", "Réalisation du produit ou du service", Process.Kind.REALISATION),
             ("S01", "Achats et fournisseurs", Process.Kind.SUPPORT),
             ("S02", "Ressources humaines et compétences", Process.Kind.SUPPORT)]


@transaction.atomic
def install(entity) -> dict[str, int]:
    out = {"categories": 0, "processes": 0}
    for n, (code, fr, en, sev) in enumerate(CATEGORIES, start=1):
        obj, created = NcCategory.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n, "default_severity": sev})
        out["categories"] += created
        if not created and any(not obj.labels.get(k) for k in ("fr", "en")):
            obj.labels = {"fr": fr, "en": en, **{k: v for k, v in obj.labels.items() if v}}
            obj.save(update_fields=["labels"])
    for code, name, kind in PROCESSES:
        _, created = Process.objects.get_or_create(entity=entity, code=code, defaults={"name": name, "kind": kind})
        out["processes"] += created
    return out
