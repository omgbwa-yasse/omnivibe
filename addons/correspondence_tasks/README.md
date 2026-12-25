# Add-on « Tâches de traitement » (`correspondence_tasks`)

Add-on **facultatif** du module 116 Correspondances (catalogue § 9) : une tâche pour chaque courrier à traiter.

- **Requiert** : 116 Correspondances (parent) et 12 Tâches
- **Version** : 0.1.0 — édition Community

## Fonctionnement

| Événement du courrier | Effet sur la tâche |
|-----------------------|--------------------|
| `mail.assigned` (imputation) | Crée « Traiter le courrier IN-… » pour l'unité, ou déplace la tâche ouverte vers la nouvelle unité |
| `mail.answered`, `mail.closed`, `mail.dismissed` | Termine la tâche ouverte (sauf si elle a des sous-tâches ouvertes) |

## Règles d'add-on respectées

- **Aucune modification du module parent** : l'add-on s'abonne aux événements de Correspondances (`handlers.py`, enregistré dans `apps.py`) et utilise les services publics de Tâches.
- **Aucune table propre** : les tâches portent `source_type = correspondence.mail` et l'identifiant du courrier ; désinstaller l'add-on laisse les tâches existantes intactes.
- **Au nom du système** : l'imputation a déjà été autorisée ; les tâches créées apparaissent « Créée par : automatique » et le journal les marque `system`.
- **Isolation des pannes** : chaque gestionnaire est protégé ; une erreur est journalisée (`omni.correspondence_tasks`) et n'affecte jamais le courrier, déjà enregistré.

## Tests

`pytest addons/correspondence_tasks` (5 tests, dont la résistance aux pannes) et le parcours web `test_addon_mail_assignment_creates_a_unit_task` dans `modules/tasks/tests/e2e`.
