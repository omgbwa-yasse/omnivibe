# 134 Helpdesk — Étape 6 : classes

```mermaid
classDiagram
  TicketCategory "0..1" <-- "*" Ticket
  TicketCategory "0..1" <-- "*" SlaRule
  Unit "0..1" <-- "*" TicketCategory : équipe par défaut
  Ticket "1" <-- "*" TicketComment
  Asset "0..1" <-- "*" Ticket
  AssetType "1" <-- "*" Asset
  Asset "1" <-- "*" AssetAssignment
  Software "1" <-- "*" License
  License "1" <-- "*" LicenseSeat
  Asset "0..1" <-- "*" LicenseSeat
```

| Classe | Patron | Champs |
|--------|--------|--------|
| TicketCategory | référence | team (Unit), is_system |
| SlaRule | — | category (nul = générale), priority, response_hours, resolution_hours |
| AssetType | T1, référence | prefix, is_workstation |
| Ticket | numéroté, T6 | number, kind, title, description, category, impact, urgency, priority, requester, asset, team, assignee, status, response_due, resolution_due, first_response_at, waiting_since, waited_minutes, resolved_at, closed_at, resolution, satisfaction, satisfaction_comment, cancel_reason, reopen_count, task_id |
| TicketComment | ajout seul | ticket, author, body, internal |
| Asset | T6 | tag, name, type, status, serial_number, manufacturer, model_ref, hostname, os, purchase_date, purchase_cost, warranty_until, holder (User), unit, location, notes, retired_on, status_reason |
| AssetAssignment | T4 | asset, user, assigned_on, returned_on, note |
| Software | — | name, publisher, is_active |
| License | — | software, kind (per_user, per_device, site), seats, license_key (**sensible**), cost, starts_on, expires_on, vendor, notes |
| LicenseSeat | T4 | license, user, asset, assigned_on, released_on |
