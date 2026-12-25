# 128 SST — Étape 6 : classes

```mermaid
classDiagram
  Site "1" --> "*" Zone
  Site "1" --> "*" Hazard
  HazardCategory "1" --> "*" Hazard
  Site "1" --> "*" Incident
  Hazard "0..1" --> "*" Incident
  Incident "1" --> "*" Victim
  Incident "1" --> "*" Witness
  Incident "0..1" --> "*" Action
  Hazard "0..1" --> "*" Action
  Inspection "0..1" --> "*" Action
  InspectionTemplate "1" --> "*" Inspection
  PpeItem "1" --> "*" PpeIssue
  PermitType "1" --> "*" WorkPermit
  Victim --> Employee : hr
  PpeIssue --> Employee : hr
  WorkPermit --> "*" Employee : workers
  Action --> Task : tasks (task_id)
```

| Classe | Patron | Champs sensibles |
|---|---|---|
| Site, HazardCategory, PpeItem, InspectionTemplate, PermitType | T1/T6 (liste, archivée) | — |
| Hazard | T6 (archivé) | — |
| Incident | T6 (jamais supprimé) | — |
| Victim | — | `injury`, `body_part`, `lost_days`, `sick_leave_from`, `sick_leave_to`, `medical_note` (masqués sans ohs.view_medical) |
| PpeIssue | T4 (mouvement) | — |
| WorkPermit | T4 | — |
| Action | lien vers une tâche du module 12 | — |
| Attachment | T12 (fichier protégé, servi par l'API) | fichiers `medical` |
