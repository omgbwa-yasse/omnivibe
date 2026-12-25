# 12 Tâches (`tasks`)

Qui fait quoi, pour quand : tâches affectées à une personne et/ou une unité, sous-tâches, échéances, priorités, « Mes tâches », « Mon unité », tableau Kanban, historique. Une tâche peut porter sur un objet d'un autre module (un courrier) sans dépendance de code.

- **Type** : module transversal (Collaboration), édition Community, LGPL-3.0
- **Requiert** : rien hors noyau (profondeur 0). Requis par 13 Projets, 16 Workflows et l'add-on [correspondence_tasks](../../addons/correspondence_tasks/README.md)
- **Version** : 0.1.0 — voir [CHANGELOG.md](CHANGELOG.md)

## Documentation

| Étape | Document |
|-------|----------|
| 1 Cadrage (décisions par défaut) | [docs/01-cadrage.md](docs/01-cadrage.md) |
| 2 Activités (A01–A10) | [docs/04-activites.md](docs/04-activites.md) |
| 3 États | [docs/05-etats.md](docs/05-etats.md) |
| 4 Classes | [docs/06-classes.md](docs/06-classes.md) |
| 5 Manifeste | [omni_manifest.yaml](omni_manifest.yaml) |
| 9 Traçabilité et qualité | [docs/07-tracabilite.md](docs/07-tracabilite.md) |
| Guide utilisateur | [docs/utilisateur.md](docs/utilisateur.md) |

## Droits et rôles

| Droit | Permet |
|-------|--------|
| `tasks.view_task` | Voir les tâches (périmètre entité ou unité) |
| `tasks.add_task` | Créer une tâche ou une sous-tâche |
| `tasks.assign_task` | Affecter à autrui, réaffecter |
| `tasks.change_task` | Modifier et faire avancer toute tâche visible |

Sans droit particulier : **la personne affectée** voit sa tâche, la prend en charge, la termine et la modifie ; **l'auteur** la voit, la modifie et peut l'annuler ; un membre de l'unité peut prendre une tâche de son unité qui n'est affectée à personne.

## API

| Méthode | Chemin | Activité |
|---------|--------|----------|
| GET | `/api/v1/tasks?entity=&scope=mine\|unit\|all&state=open\|closed\|all&q=&parent_id=&source_type=&source_id=` | A09 (chaque ligne porte `allowed_actions`) |
| POST | `/api/v1/tasks` (`parent_id` pour une sous-tâche) | A01, A02 |
| GET / PATCH | `/api/v1/tasks/{id}` | A10 / A04 |
| POST | `…/{id}/assign`, `start`, `complete`, `cancel` (`reason`), `reopen` | A03, A05–A08 |
| GET | `…/{id}/history` ; `/api/v1/tasks/assignees?entity=` | A10 ; personnes affectables |

## Pour les autres modules

Créer une tâche sur un de vos objets : `services.task.create_task(..., source=("monmodule.objet", str(id), "libellé"))`. Depuis un add-on réagissant à un événement déjà autorisé : `system=True`. Retrouver les tâches d'un objet : `GET /api/v1/tasks?source_type=…&source_id=…&state=all`.

Événements : `task.created`, `task.assigned`, `task.updated`, `task.started`, `task.completed`, `task.cancelled`, `task.reopened`.

## Démonstration et tests

```bash
python manage.py seed_correspondence_demo && python manage.py seed_tasks_demo
pytest modules/tasks addons/correspondence_tasks          # 54 tests
OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/tasks/tests/e2e
```
