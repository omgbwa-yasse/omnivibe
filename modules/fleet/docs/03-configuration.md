# 03 — Configuration

## Paramètres
| Code | Clé | Type | Défaut | Validation | Effet |
|------|-----|------|--------|------------|-------|
| P01 | `numbering.delivery_pattern` | gabarit | `LIV-{YYYY}-{SEQ:5}` | contient `{SEQ}` ; verrouillé après usage dans l'année | RG01 |
| P02 | `numbering.round_pattern` | gabarit | `TRN-{YYYY}-{SEQ:4}` | idem | RG01 |
| P03 | `documents.reminder_days` | texte | `30,7` | entiers ≤ 365 | N01, N08 |
| P04 | `fuel.anomaly_percent` | entier | 25 | 5–200 | RG10 |
| P05 | `deliveries.max_attempts` | entier | 3 | 1–10 | RG12 |
| P06 | `services.reminder_km` | entier | 500 | 0–20 000 | RG11 |
| P07 | `services.reminder_days` | entier | 15 | 0–180 | RG11 |
| P08 | `rounds.block_expired_documents` | booléen | oui | — | RG03 |
| P09 | `tracking.enabled` | booléen | oui | — | F12 |
| P10 | `deliveries.require_signature` | booléen | non | — | RG08 |

## Données de référence
| Liste | Valeurs livrées | Champs |
|-------|-----------------|--------|
| Types de véhicules | Voiture (B), Utilitaire léger (B), Camion porteur (C), Semi-remorque (CE), Moto (A), Tricycle (A), Minibus (D) | code, libellés, catégorie de permis, capacité kg et m³ par défaut |
| Types de documents | Assurance, Visite technique, Carte grise, Vignette (obligatoires) ; Licence de transport, Carte de stationnement | code, libellés, obligatoire |
| Zones | (aucune) | code, libellés |

## Séquences
| Séquence | Gabarit | Remise à zéro |
|----------|---------|---------------|
| `fleet_delivery` | P01 | annuelle |
| `fleet_round` | P02 | annuelle |

## Contrôles « module configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Gabarits valides | Oui |
| C02 | Types de véhicules définis | Oui |
| C03 | Au moins un véhicule disponible | Non |
| C04 | Au moins un chauffeur actif | Non |

## Valeurs par défaut
`python manage.py fleet_defaults` (idempotent) crée les types de véhicules et de documents ; il ne modifie jamais une valeur existante.
