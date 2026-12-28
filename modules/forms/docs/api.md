# API REST — module forms

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/forms/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Formulaires | `forms/forms` | category_id, close_at, code, description, entity_id, id, name, published_at, status, target | publish, close, reopen | duplicate, summary |
| Champs | `forms/fields` | entity_id, form_id, id, kind, label | — | — |
| Réponses | `forms/submissions` | anonymized_at, assigned_to_id, contact_id, created_at, email, entity_id, form_id, id, number, source, status | start, done, reject, spam, restore | — |
| Catégories | `forms/categories` | code, entity_id, id, name | — | — |

## Événements émis

- `forms.form.closed`
- `forms.form.published`
- `forms.submission.done`
- `forms.submission.received`
