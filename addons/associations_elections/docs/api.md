# API REST — module associations_elections

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/associations_elections/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Scrutins en ligne | `associations_elections/ballots` | election, election_id, ends_at, entity_id, id, starts_at, status | open, close, cancel | — |
| Émargements | `associations_elections/voters` | ballot, ballot_id, entity_id, id, member_id, voted_at | — | — |

## Événements émis

