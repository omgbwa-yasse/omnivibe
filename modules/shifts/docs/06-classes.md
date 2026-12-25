# 06 — Classes du module 78

```mermaid
classDiagram
  class ShiftType { code; name; starts_at; ends_at; break_minutes; color; kind; is_system; is_active }
  class WorkPost { code; name; qualification }
  class Team { code; name }
  class TeamMember { cycle_offset }
  class RotationCycle { code; name; starts_on }
  class CycleDay { index }
  class Requirement { weekday; headcount }
  class Roster { name; starts_on; ends_on; status; published_at; locked_at; reopen_reason }
  class Shift { date; starts_at; ends_at; break_minutes; kind; status; note }
  class ShiftChange { kind; before; after; reason }
  class SwapRequest { status; note; decision_note; answered_at; decided_at }
  WorkPost --> Unit
  Team --> Unit
  Roster --> Unit
  Team "1" *-- "*" TeamMember
  TeamMember --> Employee
  RotationCycle "1" *-- "1..56" CycleDay
  CycleDay --> ShiftType : null = repos
  Requirement --> WorkPost
  Requirement --> ShiftType
  Roster "1" *-- "*" Shift
  Shift --> Employee
  Shift --> ShiftType
  Shift --> WorkPost
  Shift "1" *-- "*" ShiftChange
  SwapRequest --> Shift : shift / their_shift
  SwapRequest --> Employee : requester / colleague
```

`Unit` vient du noyau, `Employee` du module 31 (`omni_hr.Employee`) : rien n'est dupliqué.

| Classe | Patron | Notes |
|--------|--------|-------|
| ShiftType, WorkPost, Team, RotationCycle | T1 type configurable, T6 garde-fou, T11 défauts | `is_system` pour les valeurs du pack ; archivage au lieu de suppression si utilisé |
| Requirement | Référentiel | Unique (poste, type, jour) |
| Roster | Cycle de vie (05) | Unique par unité et période qui ne se chevauche pas |
| Shift | T4 mouvement tracé | `starts_at` / `ends_at` en date-heure (gère la nuit, RG02) ; données de travail, sensibles au sens RH, conservées P12 ans |
| ShiftChange | T4 | Avant, après, motif, auteur |
| SwapRequest | T4, SoD1 | — |

Index : `Shift(employee, date)`, `Shift(roster, date)`, `Roster(entity, unit, starts_on)`.
