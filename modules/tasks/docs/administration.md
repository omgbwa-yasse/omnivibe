# Tâches — guide d'administration

Destinataire : l'administrateur de l'installation.

## Configuration

Aucun paramètre ni prérequis : le module est utilisable dès son activation.

## Droits à attribuer

| Droit | Pour qui |
|-------|----------|
| `tasks.view_task` | Tout le monde ; chacun voit de toute façon ses propres tâches |
| `tasks.add_task` | Tout le monde |
| `tasks.assign_task` | Chefs d'unité, secrétariat |
| `tasks.change_task` | Chefs d'unité (périmètre unité) |

Donner le périmètre **unité** plutôt qu'entité aux chefs de service.

## Add-on « Tâches de traitement »

Ajouter `correspondence_tasks` à `OMNI_ENABLED_MODULES`. Chaque imputation de courrier crée alors une tâche pour l'unité, terminée automatiquement à la réponse, la clôture ou le classement. Il n'a ni table ni paramètre ; il s'applique à tous les clients de l'installation (pas encore d'activation par client).

## Exploitation

- Pas de tâche planifiée au MVP.
- Données de démonstration : `python manage.py seed_tasks_demo`.
