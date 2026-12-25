# API REST — module condominium

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/condominium/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Copropriétés | `condominium/condominiums` | code | — | balances |
| Lots | `condominium/lots` | condominium_id, kind, owner_id | — | — |
| Clés de répartition | `condominium/keys` | condominium_id | — | — |
| Tantièmes par clé | `condominium/key-shares` | key_id, lot_id | — | — |
| Budgets prévisionnels | `condominium/budgets` | condominium_id, status, year | vote, close | regularisation |
| Lignes de budget | `condominium/budget-lines` | budget_id | — | — |
| Appels de fonds | `condominium/calls` | condominium_id, due_date, kind, status | issue, cancel | — |
| Quotes-parts appelées | `condominium/call-shares` | call_id, lot_id, owner_id | — | — |
| Dépenses | `condominium/expenses` | budget_id, condominium_id, date, key_id | — | post |
| Assemblées générales | `condominium/assemblies` | condominium_id, date, status | convene, hold, close, cancel | — |
| Résolutions | `condominium/resolutions` | assembly_id, result | — | votes |
| Votes | `condominium/votes` | lot_id, resolution_id | — | — |
| Travaux | `condominium/works` | condominium_id, status | approve, start, finish, cancel | — |

## Événements émis

- `condominium.assembly.closed`
- `condominium.assembly.convened`
- `condominium.budget.voted`
- `condominium.call.issued`
- `condominium.works.approved`
