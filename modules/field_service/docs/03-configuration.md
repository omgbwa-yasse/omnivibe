# 77 Interventions terrain — Configuration

## Paramètres
| Code | Clé | Type | Défaut | Validation | Effet |
|------|-----|------|--------|------------|-------|
| P01 | `numbering.intervention_pattern` | Gabarit | `{TYPE}-{YYYY}-{SEQ:5}` | contient {SEQ} ; verrouillé après usage | RG01 |
| P02 | `schedule.default_minutes` | Entier | 60 | 15–1440 | Durée si le type n'en a pas (RG11) |
| P03 | `schedule.allow_overlap` | Booléen | Non | — | RG02 |
| P04 | `checkin.max_distance_m` | Entier | 500 | 0–50 000 ; 0 = pas de contrôle | RG09 |
| P05 | `completion.signature_default` | Booléen | Oui | — | Valeur par défaut de « signature exigée » pour un nouveau type |
| P06 | `reminders.enabled` | Booléen | Oui | — | F12 |

## Listes de valeurs
| Liste | Défauts | Champs |
|-------|---------|--------|
| Types d'intervention | Installation (INS, 120 min), Dépannage (DEP, 60), Entretien (ENT, 90), Contrôle réglementaire (CTR, 60), Livraison et mise en service (LIV, 45) | code, libellés, préfixe, type (corrective / préventive / installation / autre), durée, compétence exigée, signature exigée, liste de contrôle, actif |
| Motifs de visite manquée | Client absent, Accès impossible, Pièce manquante, Matériel inadapté, Annulé sur place, Autre | code, libellés, actif |

Liste de contrôle d'un type : `[{"key": "power_off", "label": "Alimentation coupée", "kind": "bool|text|number", "required": true}]`.

## Contrôles « configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Un type d'intervention actif | Oui |
| C02 | Gabarit valide | Oui |
| C03 | Un technicien actif | Oui |
| C04 | Au moins un planificateur (`field_service.dispatch`) | Non |

## Valeurs par défaut
`field_service_defaults --entity` : 5 types (avec listes de contrôle de base) et 6 motifs. Idempotent par code.
