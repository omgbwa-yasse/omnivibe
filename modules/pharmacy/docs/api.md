# API REST — module pharmacy

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/pharmacy/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Médicaments | `pharmacy/medicines` | atc_code, controlled, entity_id, form, inn, prescription_required | — | — |
| Ordonnances | `pharmacy/prescriptions` | entity_id, insurer_id, number, patient_id, prescribed_on, status | cancel, close | remaining |
| Lignes d'ordonnance | `pharmacy/prescription-lines` | entity_id, medicine_id, prescription_id | — | — |
| Délivrances | `pharmacy/dispensations` | date, entity_id, invoice_id, number, patient_id, prescription_id, status | dispense, cancel | — |
| Lignes de délivrance | `pharmacy/dispensation-lines` | dispensation_id, entity_id, medicine_id | — | — |
| Registre des stupéfiants | `pharmacy/controlled-register` | date, entity_id, lot, medicine_id, patient_id | — | — |

## Événements émis

- `pharmacy.dispensation.done`
