# API REST — module money_transfer

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/money_transfer/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Transferts | `money_transfer/transfers` | blocked, corridor_id, entity_id, number, pay_agent_id, purpose_type_id, send_agent_id, sender_id, sender_id_type_id, settlement_id, status | hold, release, pay, cancel, reject | quote, send, pay_out, mark_paid_abroad, unblock, refund_expired |
| Modifications du bénéficiaire | `money_transfer/amendments` | entity_id, status, transfer_id | apply, refuse | — |
| Tentatives de paiement | `money_transfer/payout-attempts` | agent_id, entity_id, success, transfer_id | — | — |
| Bénéficiaires habituels | `money_transfer/saved-receivers` | entity_id, name, sender_id | — | — |
| Opérations de change | `money_transfer/exchanges` | agent_id, customer_id, entity_id, foreign_currency, id_document_type_id, number, side, status | cancel | — |
| Cours | `money_transfer/rates` | base, entity_id, published_by_id, quote | — | publish |
| Fonds de caisse | `money_transfer/floats` | agent_id, currency, entity_id | — | positions |
| Mouvements de caisse | `money_transfer/float-movements` | entity_id, float_id, kind | — | — |
| Approvisionnements | `money_transfer/float-requests` | agent_id, approved_by_id, direction, entity_id, status | approve, refuse, execute | — |
| Arrêtés de caisse | `money_transfer/till-counts` | agent_id, currency, date, entity_id, status | validate | — |
| Relevés de commissions | `money_transfer/commission-statements` | agent_id, entity_id, status | approve, pay | compute |
| Lignes de commission | `money_transfer/commission-lines` | entity_id, exchange_id, role, statement_id, transfer_id | — | — |
| Règlements correspondants | `money_transfer/settlements` | correspondent_id, entity_id, status | confirm, settle | compute |
| Points de service | `money_transfer/agents` | code, country, entity_id, kind, name, parent_id, status | suspend, reactivate, terminate | — |
| Correspondants | `money_transfer/correspondents` | code, country, entity_id, is_active, name | — | — |
| Corridors | `money_transfer/corridors` | code, correspondent_id, entity_id, is_active, to_country | — | — |
| Grille de frais | `money_transfer/fee-bands` | corridor_id, entity_id | — | — |
| Devises | `money_transfer/currencies` | code, entity_id, for_exchange, is_active, name | — | — |
| Motifs d'envoi | `money_transfer/purposes` | code, entity_id, is_active, name | — | — |
| Pièces d'identité | `money_transfer/id-documents` | code, entity_id, is_active, name | — | — |

## Événements émis

- `money_transfer.agent.suspended`
- `money_transfer.commission.paid`
- `money_transfer.float.high`
- `money_transfer.float.low`
- `money_transfer.float.moved`
- `money_transfer.rate.published`
- `money_transfer.settlement.settled`
- `money_transfer.transfer.amended`
- `money_transfer.transfer.available`
- `money_transfer.transfer.blocked`
- `money_transfer.transfer.cancelled`
- `money_transfer.transfer.expired`
- `money_transfer.transfer.held`
- `money_transfer.transfer.paid`
