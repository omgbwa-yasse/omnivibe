# 35 Maintenance — Étape 3 : configuration

## 3.1 Paramètres

| Code | Clé | Libellé | Type | Défaut | Portée | Verrou après usage |
|------|-----|---------|------|--------|--------|--------------------|
| P01 | `numbering.work_order_pattern` | Format du n° d'ordre de travail | Gabarit | `OT-{YYYY}-{SEQ:5}` | Entité | Oui (1er OT de l'année) |
| P02 | `numbering.request_pattern` | Format du n° de demande | Gabarit | `DI-{YYYY}-{SEQ:5}` | Entité | Oui |
| P03 | `numbering.equipment_pattern` | Format du code équipement | Gabarit | `{TYPE}-{SEQ:5}` | Entité | Oui (1er équipement) |
| P04 | `labor.hourly_rate` | Coût horaire par défaut | Décimal ≥ 0 | 0 | Organisation, entité | Non |
| P05 | `work_order.validation_required` | Validation après exécution | Booléen | Oui | Entité | Non |
| P06 | `work_order.require_failure_codes` | Codes défaillance obligatoires en correctif | Booléen | Oui | Entité | Non |
| P07 | `preventive.lead_days` | Avance de génération du préventif (jours) | Entier 0–90 | 7 | Entité | Non |
| P08 | `work_order.create_tasks` | Une tâche (12) par opération | Booléen | Non | Entité | Non |
| P09 | `request.equipment_optional` | Demande possible sans équipement | Booléen | Oui | Entité | Non |
| P10 | `meter.strictly_increasing` | Refuser un relevé inférieur au précédent | Booléen | Oui | Entité | Non |

Sections : Numérotation (P01–P03), Coûts (P04), Ordres de travail (P05, P06, P08), Préventif (P07), Demandes et compteurs (P09, P10).

## 3.2 Listes de valeurs

| Liste | Valeurs livrées | Règles |
|-------|-----------------|--------|
| `EquipmentType` | Machine (MACH), Véhicule (VEH, compteur km), Installation (INST — bâtiments), Informatique (IT), Outillage (OUT), Équipement de sécurité (SECU) | Préfixe, criticité par défaut, unité de compteur par défaut, caractéristiques ; non supprimable si utilisé |
| `FailureMode` | Ne démarre pas, arrêt intempestif, fuite, bruit/vibration anormal, surchauffe, rupture, sortie hors tolérance, autre | ISO 14224 |
| `FailureCause` | Usure, défaut de conception, mauvaise utilisation, défaut de maintenance, cause externe, inconnue | ISO 14224 |
| `Remedy` | Remplacement, réparation, réglage, nettoyage, modification, remise en marche | ISO 14224 |

Livrées par `defaults.py` (idempotent, compléter sans écraser).

## 3.3 Séquences

| Séquence | Paramètre | Remise à zéro | Sans trou |
|----------|-----------|---------------|-----------|
| `maintenance.work_order` | P01 | Annuelle | Oui |
| `maintenance.request` | P02 | Annuelle | Oui |
| `maintenance.equipment` | P03 | Jamais | Oui |

## 3.4 Modèles

`maintenance_work_order` : bon de travail PDF (module 121) — variables `wo.number`, `wo.title`, `equipment.code`, `equipment.name`, `operations`, `technician`.

## 3.6 Contrôles « module configuré »

| # | Contrôle | Bloquant |
|---|----------|----------|
| C01 | Au moins un site actif | Oui |
| C02 | Au moins un type d'équipement actif | Oui |
| C03 | Gabarits P01–P03 valides | Oui |
| C04 | Codes défaillance présents si P06 | Non |

## 3.10 Valeurs par défaut

`defaults.install(entity)` : types, modes, causes, remèdes ; renvoie les compteurs ; commande `manage.py maintenance_defaults`.
