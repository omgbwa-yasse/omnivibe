# API REST — module hospital

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/hospital/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Patients | `hospital/patients` | birth_date, contact_id, entity_id, id, insurer_id, number | — | record, vaccination_card |
| Services d'hospitalisation | `hospital/wards` | code, entity_id, id, kind, name | — | — |
| Lits | `hospital/beds` | code, entity_id, id, status, ward_id | clean, close, reopen | — |
| Consultations | `hospital/encounters` | date, entity_id, id, invoice_id, kind, number, patient_id, practitioner_id, status | close, bill, cancel | — |
| Hospitalisations | `hospital/admissions` | admitted_on, bed_id, discharged_on, entity_id, id, invoice_id, number, patient_id, practitioner_id, status | discharge, bill, cancel | — |
| Prescriptions | `hospital/prescriptions` | encounter_id, entity_id, id | — | — |
| Actes et fournitures | `hospital/acts` | admission_id, date, description, encounter_id, entity_id, id, kind, performed_by_id, product_id | — | — |
| Grossesses | `hospital/pregnancies` | due_date, entity_id, id, last_period, midwife_id, patient_id, risk, status | — | end |
| Consultations prénatales | `hospital/antenatal-visits` | date, entity_id, id, next_visit, pregnancy_id | — | — |
| Accouchements | `hospital/deliveries` | date, entity_id, id, mode, practitioner_id | — | — |
| Nouveau-nés | `hospital/newborns` | delivery_id, entity_id, id, patient_id | — | — |
| Vaccins | `hospital/vaccines` | code, entity_id, id, name | — | — |
| Calendrier vaccinal | `hospital/vaccination-schedule` | entity_id, id, label, vaccine_id | — | — |
| Vaccinations | `hospital/vaccinations` | date, entity_id, given_by_id, id, next_due, patient_id, vaccine_id | — | — |
| Modalités d'imagerie | `hospital/imaging-modalities` | code, entity_id, id, name | — | — |
| Imagerie | `hospital/imaging` | encounter_id, entity_id, id, modality_id, number, patient_id, performed_at, radiologist_id, reported_at, scheduled_at, status, urgent | schedule, perform, report, cancel | — |
| Salles d'opération | `hospital/operating-rooms` | code, entity_id, id, name | — | — |
| Bloc opératoire | `hospital/surgeries` | admission_id, anaesthetist_id, ended_at, entity_id, id, number, patient_id, planned_at, room_id, started_at, status, surgeon_id | start, finish, cancel | — |

## Événements émis

- `hospital.admission.billed`
- `hospital.admission.discharged`
- `hospital.encounter.billed`
- `hospital.encounter.closed`
- `hospital.imaging.performed`
- `hospital.imaging.reported`
- `hospital.imaging.scheduled`
- `hospital.surgery.cancelled`
- `hospital.surgery.done`
- `hospital.surgery.started`
