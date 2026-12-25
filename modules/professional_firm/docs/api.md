# API REST — module professional_firm

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/professional_firm/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Dossiers | `professional_firm/matters` | area_id, client_id, court_ref_id, entity_id, number, responsible_id, status, title | open, suspend, resume, close, archive | check_conflicts, trust, transfer_trust, report |
| Parties | `professional_firm/parties` | contact_id, entity_id, matter_id, role | — | — |
| Équipe | `professional_firm/team` | entity_id, matter_id, user_id | — | — |
| Phases | `professional_firm/phases` | entity_id, matter_id, name | — | — |
| Lettres de mission | `professional_firm/letters` | entity_id, matter_id, status | send, sign, terminate | — |
| Contrôles de conflit | `professional_firm/conflict-checks` | entity_id, matter_id, waived_by_id | — | — |
| Pièces du dossier | `professional_firm/documents` | entity_id, kind, matter_id, title | — | — |
| Délais | `professional_firm/deadlines` | entity_id, kind, matter_id, owner_id, title | — | complete |
| Identification des clients | `professional_firm/client-checks` | approved_by_id, client_id, entity_id, risk, status | approve, refuse | — |
| Temps passés | `professional_firm/time` | activity_id, approved_by_id, bill_id, description, entity_id, matter_id, phase_id, status, user_id | approve, write_off | — |
| Débours | `professional_firm/disbursements` | bill_id, entity_id, label, matter_id, type_id | — | — |
| Fonds clients | `professional_firm/trust` | entity_id, kind, matter_id | — | — |
| Notes d'honoraires | `professional_firm/bills` | entity_id, matter_id, number, status | issue, cancel | prebill, record_payment |
| Lignes de pré-facture | `professional_firm/bill-lines` | bill_id, description, disbursement_id, entity_id, kind, time_id | — | — |
| Encaissements | `professional_firm/bill-payments` | bill_id, entity_id | — | — |
| Domaines | `professional_firm/areas` | code, entity_id, is_active, name | — | — |
| Codes d'activité | `professional_firm/activities` | code, entity_id, is_active, name | — | — |
| Types de débours | `professional_firm/expense-types` | code, entity_id, is_active, name | — | — |
| Juridictions | `professional_firm/courts` | code, entity_id, is_active, name | — | — |
| Barème horaire | `professional_firm/rates` | area_id, entity_id, user_id | — | — |

## Événements émis

- `professional_firm.bill.issued`
- `professional_firm.client.identified`
- `professional_firm.deadline.reminder`
- `professional_firm.engagement.signed`
- `professional_firm.matter.closed`
- `professional_firm.matter.opened`
- `professional_firm.trust.posted`
