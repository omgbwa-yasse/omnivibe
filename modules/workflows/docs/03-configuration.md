# 16 Workflows — Configuration

## Paramètres (Administration › Paramètres › Workflows)

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | numbering.pattern | voir manifeste | Format du numéro d'une demande |
| P02 | reminder_days | 3 | Relance après N jours d'attente d'une étape |
| P03 | escalation_days | 2 | Escalade N jours ouvrés après l'échéance |
| P04 | external_link_hours | 72 | Durée de validité d'un lien de décision externe |
| P05 | allow_self_approval | non | Le demandeur peut-il décider de sa propre demande |
| P06 | delegation_max_days | 90 | Durée maximale d'une délégation |
| P07 | trigger_max_depth | 3 | Profondeur maximale d'enchaînement des déclencheurs |
| P08 | reject_needs_comment | oui | Un refus doit être motivé |
| P09 | item_max_mb | 20 | Taille maximale d'une pièce |
| P10 | default_due_days | 3 | Délai d'une étape sans délai propre |

## Données de référence installées

Catégories (Achats, Ressources humaines, Finances, Juridique, Autre) et un calendrier ouvré par défaut
(week-end samedi-dimanche). Ajoutez les jours fériés de l'année dans *Calendriers › Jours fériés*.

## Contrôles de configuration

- C01 : un calendrier ouvré par défaut existe.
- C02 : au moins un circuit est publié.

## Tâche planifiée

`python manage.py workflows_daily`, chaque nuit : relances, escalades.
