# 38 Qualité — Configuration

## Paramètres
| Code | Clé | Type | Défaut | Validation | Effet |
|------|-----|------|--------|------------|-------|
| P01 | `numbering.nc_pattern` | Gabarit | `NC-{YYYY}-{SEQ:4}` | contient {SEQ} ; verrouillé après usage | RG01 |
| P02 | `numbering.action_pattern` | Gabarit | `AC-{YYYY}-{SEQ:4}` | idem | RG01 |
| P03 | `analysis.required_from` | Choix | `major` | minor / major / critical | RG02 |
| P04 | `action.default_days` | Entier | 30 | 1–365 | RG08 |
| P05 | `action.create_task` | Booléen | Non | — | Tâche (12) par action |
| P06 | `nc.close_minor_without_action` | Booléen | Oui | — | F07 |
| P07 | `action.reminder_every_days` | Entier | 7 | 1–60 | F10 |

## Listes de valeurs
| Liste | Défauts | Champs |
|-------|---------|--------|
| Catégories de NC | Produit, Service, Processus, Fournisseur, Hygiène et sécurité, Environnement, Documentaire, Autre | code, libellés, gravité par défaut, actif |

Énumérations fermées : source, gravité, traitement du produit, méthode d'analyse, 5 M, type d'action, type de processus.

## Contrôles « configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins une catégorie de NC active | Oui |
| C02 | Gabarits valides | Oui |
| C03 | Au moins un processus avec un pilote | Non |
| C04 | Au moins un détenteur de `quality.verify` | Non |

## Valeurs par défaut
`quality_defaults --entity` : 8 catégories et 6 processus types (Pilotage, Commercial, Réalisation, Achats, Ressources humaines, Amélioration), sans pilote. Idempotent par code.
