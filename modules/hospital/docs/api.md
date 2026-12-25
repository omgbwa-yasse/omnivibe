# API REST — module hospital

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/hospital/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Patients | `hospital/patients` | contact_id, entity_id, insurer_id, number | — | record |
| Services d'hospitalisation | `hospital/wards` | code, entity_id, kind, name | — | — |
| Lits | `hospital/beds` | code, entity_id, status, ward_id | clean, close, reopen | — |
| Consultations | `hospital/encounters` | date, entity_id, invoice_id, kind, number, patient_id, practitioner_id, status | close, bill, cancel | — |
| Hospitalisations | `hospital/admissions` | bed_id, entity_id, invoice_id, number, patient_id, practitioner_id, status | discharge, bill, cancel | — |
| Prescriptions | `hospital/prescriptions` | encounter_id, entity_id | — | — |
| Actes et fournitures | `hospital/acts` | admission_id, description, encounter_id, entity_id, kind, performed_by_id, product_id | — | — |

## Événements émis

- `hospital.admission.billed`
- `hospital.admission.discharged`
- `hospital.encounter.billed`
- `hospital.encounter.closed`
