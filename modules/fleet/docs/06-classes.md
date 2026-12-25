# 06 — Classes

```mermaid
classDiagram
  VehicleType "1" --> "*" Vehicle
  Vehicle "1" --> "*" VehicleDocument
  DocumentType "1" --> "*" VehicleDocument
  Vehicle "1" --> "*" OdometerReading
  Vehicle "1" --> "*" FuelEntry
  Vehicle "1" --> "*" Expense
  Vehicle "1" --> "*" Incident
  Vehicle "1" --> "*" Service
  Driver "1" --> "*" Round
  Vehicle "1" --> "*" Round
  Round "1" --> "*" Delivery
  Zone "1" --> "*" Delivery
  Delivery "1" --> "*" DeliveryEvent
```

| Classe | Patron | Champs principaux | Sensible |
|--------|--------|-------------------|----------|
| VehicleType | T1, référentiel | code, labels, licence_category, capacity_kg, capacity_m3 | — |
| DocumentType | T1, référentiel | code, labels, mandatory | — |
| Zone | référentiel | code, labels | — |
| Vehicle | T6 | plate (unique/entité), type, make, model, year, vin, energy, capacity_kg, capacity_m3, reference_consumption, odometer, unit, default_driver, status, status_reason, retired_on | — |
| Driver | — | user (unique/entité), licence_number, licence_categories (JSON), licence_expires_on, phone, is_active, last_reminder | licence_number |
| VehicleDocument | — | vehicle, type, reference, issuer, issued_on, expires_on, cost, last_reminder | — |
| OdometerReading | — | vehicle, at, km, source (manual, fuel, round_start, round_end) | — |
| FuelEntry | — | vehicle, driver(user), on, litres, amount, odometer, full_tank, station, consumption, anomaly | — |
| Expense | — | vehicle, on, kind, amount, label, incident, round | — |
| Incident | — | vehicle, driver(user), at, kind, severity, liability, description, cost, status, closed_at | description |
| Service | — | vehicle, label, interval_km, interval_months, last_done_on, last_done_km, next_due_km, next_due_on, last_reminder, is_active | — |
| Round | T4 | number, date, vehicle, driver, status, start_km, end_km, started_at, completed_at, notes | — |
| Delivery | T4, T8 | number, tracking_code, contact, recipient_name, recipient_phone, address, zone, planned_on, window, packages, weight_kg, volume_m3, origin, instructions, status, round, sequence, attempts, delivered_at, received_by, signature_image, proof_hash, failure_reason, failure_note | recipient_*, address, signature_image |
| DeliveryEvent | journal | delivery, at, actor, status, text | — |
