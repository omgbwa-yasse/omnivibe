# 125 Protection des données personnelles — Configuration

## Paramètres
| Code | Clé | Libellé | Type | Défaut | Validation |
|------|-----|---------|------|--------|-----------|
| P01 | `numbering.request_pattern` | Format du n° de demande | Gabarit | `DDP-{YYYY}-{SEQ:4}` | contient `{SEQ}`, verrouillé après la première demande de l'année |
| P02 | `numbering.breach_pattern` | Format du n° de violation | Gabarit | `VIO-{YYYY}-{SEQ:3}` | idem |
| P03 | `requests.response_days` | Délai de réponse (jours) | Entier | 30 | 1–90 |
| P04 | `requests.extension_days` | Prolongation maximale (jours) | Entier | 60 | 0–90 |
| P05 | `breaches.notify_hours` | Délai de notification d'une violation (heures) | Entier | 72 | 1–720 |
| P06 | `registry.review_months` | Périodicité de revue d'un traitement (mois) | Entier | 12 | 1–60 |
| P07 | `requests.reminder_days` | Rappels avant l'échéance d'une demande | Texte | `7,2` | entiers 0–90 |
| P08 | `authority.name` | Autorité de contrôle | Texte | (vide) | libellé affiché ; fourni par le pack pays |
| P09 | `requests.retention_months` | Conservation de l'identité des demandeurs (mois) | Entier | 36 | 6–120 |
| P10 | `numbering.processing_pattern` | Format du n° de traitement | Gabarit | `TRT-{SEQ:4}` | contient `{SEQ}` ; jamais remis à zéro |

Les délais par défaut sont ceux du RGPD. Ils se règlent par entité, et un pack pays les remplace.

## Listes de valeurs
| Liste | Défauts | Champs |
|-------|---------|--------|
| Catégories de données | Identité, coordonnées, vie professionnelle, données financières, données de connexion, localisation, image et voix ; données sensibles : santé, biométrie, opinions, religion, origine, vie sexuelle, syndicat, condamnations | code, libellés, sensible, actif |

Les listes fermées sont fixées par le règlement : bases légales, types de demande, nature d'une violation, niveaux de risque.

## Contrôles « configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins un DPO (`privacy.manage`) | Non |
| C02 | Gabarits de numérotation valides | Oui |
| C03 | Au moins une catégorie de données active | Oui |
| C04 | Le registre contient au moins un traitement actif | Non |

## Postes types
| Poste | Droits |
|-------|--------|
| DPO | tous les droits du module |
| Correspondant protection des données | `view`, `handle` |
| Direction | `view`, `report` |
| Tous les salariés | `declare` |

## Valeurs par défaut
`privacy_defaults --entity <id>` installe les 16 catégories de données. La commande est idempotente et ne remplace aucune personnalisation.
