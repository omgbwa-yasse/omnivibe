# API REST — module workflows

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/workflows/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Circuits | `workflows/definitions` | category_id, code, description, entity_id, id, name, previous_id, status | publish, retire | new_version |
| Étapes | `workflows/steps` | assignee_position_id, assignee_unit_id, assignee_user_id, definition_id, entity_id, id, kind, name | — | — |
| Transitions | `workflows/transitions` | definition_id, entity_id, id, name, source_id, target_id | — | — |
| Demandes | `workflows/instances` | current_step_id, definition_id, entity_id, id, number, priority, requester_id, requester_unit_id, status | submit, cancel | — |
| Étapes à décider | `workflows/tasks` | acting_for_id, assignee_unit_id, assignee_user_id, decided_by_id, entity_id, id, instance_id, status, step_id | — | approve, reject, reassign, issue_link |
| Listes de contrôle | `workflows/checklist` | done_by_id, entity_id, id, is_done, label, task_id | — | tick |
| Signatures | `workflows/signatures` | entity_id, id, signer_id, status, task_id | — | sign, refuse |
| Pièces | `workflows/items` | entity_id, id, instance_id, is_current, kind, name, previous_id | — | — |
| Observateurs | `workflows/watchers` | entity_id, id, instance_id, user_id | — | — |
| Journal des demandes | `workflows/journal` | action, entity_id, id, instance_id, task_id, user_id | — | — |
| Délégations et intérims | `workflows/delegations` | definition_id, delegate_id, delegator_id, entity_id, id, is_active | — | — |
| Liens de décision externe | `workflows/external-links` | entity_id, id, task_id | — | — |
| Déclencheurs | `workflows/triggers` | action, definition_id, description, entity_id, event, id, is_enabled, name | — | test |
| Versions des déclencheurs | `workflows/trigger-versions` | entity_id, id, trigger_id | — | — |
| Exécutions des déclencheurs | `workflows/trigger-runs` | entity_id, event, id, status, trigger_id | — | — |
| Catégories de circuits | `workflows/categories` | code, entity_id, id, name | — | — |
| Calendriers ouvrés | `workflows/calendars` | entity_id, id, name | — | — |
| Jours fériés | `workflows/holidays` | calendar_id, date, entity_id, id, label | — | — |

## Événements émis

- `workflows.definition.published`
- `workflows.definition.retired`
- `workflows.instance.approved`
- `workflows.instance.cancelled`
- `workflows.instance.rejected`
- `workflows.instance.submitted`
- `workflows.step.activated`
- `workflows.step.decided`
- `workflows.step.overdue`
- `workflows.step.reminder`
- `workflows.step.signed`
