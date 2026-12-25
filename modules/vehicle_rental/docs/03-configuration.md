# 63 Location de véhicules — Configuration

## 1. Paramètres

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | `numbering.reservation_pattern` | `RES-{YYYY}-{SEQ:5}` | Numéro des réservations (verrouillé après usage) |
| P02 | `numbering.agreement_pattern` | `LOC-{YYYY}-{SEQ:5}` | Numéro des contrats |
| P03 | `fuel.price_per_eighth` | 6 000 | RG06 |
| P04 | `return.grace_hours` | 2 | RG03 |
| P05 | `invoice.tax_rate` | 19,25 | Taux de taxe des factures |
| P06 | `driver.min_licence_years` | 2 | RG11 (la catégorie peut l'augmenter) |
| P07 | `documents.block_expired` | oui | RG12 |
| P08 | `deposit.release_days` | 7 | RG13 ; 0 = restitution manuelle |
| P09 | `deposit.default_method` | carte | Mode de caution |
| P10 | `fines.admin_fee` | 5 000 | RG16 |
| P11 | `damages.charge_beyond_excess` | non | RG14 |
| P12 | `extension.max_days` | 30 | RG15 |
| P13 | `service.interval_km` | 10 000 | Prochain entretien après une immobilisation « entretien » |
| P14 | `service.block_when_due` | non | RG19 |
| P15 | `reservation.hold_hours` | 24 | RG20 |
| P16 | `garage.auto_order` | oui | RG18 (si 49 est installé) |
| P17 | `overdue.alert_hours` | 1 | RG21 |

Portée : organisation puis entité (P01, P02 : entité).

## 2. Listes de valeurs livrées (`defaults.py`)

| Liste | Valeurs |
|---|---|
| Catégories | Économique (ECMN, 25 000, franchise 300 000), SUV / 4x4 (IFMN, 60 000, 25 ans, 3 ans de permis), Utilitaire (FVMN) |
| Options | Rachat partiel (franchise 100 000), rachat total (0), siège enfant (4 unités, 10 j max), GPS (3 unités), chauffeur, livraison (par location) |
| Dégressivité | 7 jours −10 %, 28 jours −25 % |
| Barème des dommages | Rétroviseur, pare-chocs, pare-brise, pneu, jante, salissure |
| Agences, saisons, allers simples | Aucune : propres à chaque loueur |

## 3. Séquences
Réservation (P01) et contrat (P02), annuelles, par entité, sans trou.

## 4. Contrôles « module configuré »

| Code | Contrôle | Bloquant |
|---|---|---|
| C01 | Une catégorie active avec un tarif | Oui |
| C02 | Au moins une agence | Non |
| C03 | Véhicules en service assurés | Non |
| C04 | Franchise renseignée sur chaque catégorie | Non |

## 5. Tâche planifiée
`vehicle_rental_daily` à 6 h : réservations expirées (P15), retours en retard (P17), cautions à restituer (P08), entretiens dus.
