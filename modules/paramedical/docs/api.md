# API REST — module paramedical

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/paramedical/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Disciplines | `paramedical/disciplines` | code, entity_id, name | — | — |
| Dossiers | `paramedical/files` | closed_on, contact_id, discipline_id, entity_id | — | balance |
| Forfaits | `paramedical/packages` | entity_id, file_id, invoice_id | — | bill |
| Séances | `paramedical/sessions` | entity_id, file_id, invoice_id, package_id, practitioner_id, starts_at, status | done, no_show, cancel | — |

## Événements émis

- `paramedical.session.done`
- `paramedical.session.no_show`
