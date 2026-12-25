# 35 Maintenance — Étape 6 : classes

```mermaid
classDiagram
  Unit "1" <-- "*" Site
  Site "1" <-- "*" Location
  Location "0..1" <-- "*" Location : parent
  EquipmentType "1" <-- "*" Equipment
  Site "1" <-- "*" Equipment
  Location "0..1" <-- "*" Equipment
  Equipment "0..1" <-- "*" Equipment : parent
  Equipment "1" <-- "*" EquipmentMove
  Equipment "1" <-- "*" Meter
  Meter "1" <-- "*" MeterReading
  Equipment "1" <-- "*" EquipmentPart
  SparePart "1" <-- "*" EquipmentPart
  Equipment "0..1" <-- "*" MaintenanceRequest
  MaintenanceRequest "0..1" -- "0..1" WorkOrder
  Equipment "0..1" <-- "*" WorkOrder
  MaintenancePlan "0..1" <-- "*" WorkOrder
  TaskList "1" <-- "*" TaskListStep
  TaskList "0..1" <-- "*" MaintenancePlan
  Equipment "1" <-- "*" MaintenancePlan
  Meter "0..1" <-- "*" MaintenancePlan
  WorkOrder "1" <-- "*" WorkOrderOperation
  WorkOrder "1" <-- "*" LaborEntry
  WorkOrder "1" <-- "*" PartUsage
  SparePart "1" <-- "*" PartUsage
  FailureMode "0..1" <-- "*" WorkOrder
  FailureCause "0..1" <-- "*" WorkOrder
  Remedy "0..1" <-- "*" WorkOrder
```

## Dictionnaire (champs principaux ; tous héritent d'`OmniModel` sauf les listes `OmniReferenceModel`)

| Classe | Patron | Champs |
|--------|--------|--------|
| Site | T3, T10 | code, name, unit → org.Unit, address, is_active |
| Location | T3 | site, parent, code, name, kind (building, floor, room, area) |
| EquipmentType | T1 (référence) | prefix, default_criticality, meter_unit, spec_fields (JSON : liste de {code, label, type}) |
| Equipment | T6 | code (séq.), name, type, site, location, parent, criticality (A/B/C), status (in_service, down, out_of_service, scrapped), status_reason, manufacturer, model_ref, serial_number, commissioned_on, warranty_until, replacement_value, specs (JSON validé par le type), scrapped_on, qr_token |
| EquipmentMove | T4 | equipment, from_location, to_location, moved_at, reason |
| Meter | — | equipment, name, unit, current_value, last_read_at |
| MeterReading | append-only | meter, value, read_at, note |
| SparePart | T6 | code, name, unit, unit_cost, is_active |
| EquipmentPart | — | equipment, part, quantity |
| FailureMode, FailureCause, Remedy | référence | code, labels |
| TaskList | — | name, estimated_minutes, is_active |
| TaskListStep | — | task_list, order, label, mandatory, expects_measure |
| MaintenancePlan | T6 | name, kind (preventive, regulatory), equipment, task_list, trigger (calendar, meter, both), interval_days, meter, interval_value, lead_days (surcharge P07), stops_equipment, inspection_body, last_done_on, last_done_value, next_due_on, is_active |
| MaintenanceRequest | numéroté | number, equipment, location, description, urgency (low, normal, high, stopped), detection, status (new, converted, rejected), reject_reason, work_order |
| WorkOrder | numéroté, T6 | number, kind (corrective, preventive, regulatory, improvement), title, description, equipment, plan, priority (low, normal, high, urgent), status, due_on, planned_start, technician → User, unit, stops_equipment, started_at, finished_at, downtime_minutes, report, failure_mode/cause, remedy, external_cost, contractor, inspection_result (compliant, non_compliant), certificate_ref, hold_reason, cancel_reason, validated_by, validated_at |
| WorkOrderOperation | — | work_order, order, label, mandatory, expects_measure, done, measure, result_note, done_at, task_id (12) |
| LaborEntry | — | work_order, technician, work_date, minutes, hourly_rate (figé) |
| PartUsage | — | work_order, part, quantity, unit_cost (figé) |

Champs sensibles : aucun (pas de donnée personnelle au-delà de l'utilisateur). Montants en `Decimal(14,2)`, devise de l'entité.
