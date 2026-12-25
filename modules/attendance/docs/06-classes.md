# 33 Présences et congés — Étape 6 : modèle de classes et dictionnaire des données

Statut : **implémenté** (21/12/2026). Précédent : `05-etats.md`. Code : `modules/attendance/models/` (`reference.py`, `time.py`, `leave.py`, `period.py`), exportés par `models/__init__.py`.

Toutes les classes héritent de `OmniModel` (clé UUID `id`, `entity` — cloisonnement T10, `created_at`, `updated_at`, `created_by`, `updated_by`) sauf les lignes techniques `ScheduleDay` et `ScheduleSlot` (rattachées à leur horaire, même entité). Les noms techniques sont en anglais ; les libellés sont traduisibles (`gettext_lazy`).

Conventions du dictionnaire : **Obl.** = obligatoire ; **Sens.** = sensible (masqué sans `attendance.view_confidential` ou hors RH) ; **Trad.** = libellé traduisible ; **Modif.** = modifiable après création (`Oui`, `Non`, `Avant clôture`, `Verrouillé` = RG06).

---

## 1. SD01 — Horaires

```mermaid
classDiagram
  class WorkSchedule {
    +UUID id
    +str code
    +str name
    +str kind
    +int cycle_weeks
    +date cycle_start
    +int flexible_weekly_minutes
    +int late_tolerance
    +bool is_default
    +bool is_active
    +bool is_system
    +int order
    +weekly_minutes() int
  }
  class ScheduleDay {
    +int week
    +int weekday
    +is_rest() bool
  }
  class ScheduleSlot {
    +int week
    +int weekday
    +time starts_at
    +time ends_at
    +int break_minutes
    +minutes() int
  }
  class ScheduleAssignment {
    +FK employee
    +date starts_on
    +date ends_on
  }
  WorkSchedule "1" *-- "7..n" ScheduleDay : days
  WorkSchedule "1" *-- "0..n" ScheduleSlot : slots
  WorkSchedule "1" <-- "0..n" ScheduleAssignment : schedule
```

| Classe | Champ | Type | Obl. | Défaut | Contraintes | Sens. | Trad. | Modif. | Description |
|--------|-------|------|------|--------|-------------|-------|-------|--------|-------------|
| `WorkSchedule` | `code` | Char(30) | oui | — | unique par entité (`att_schedule_code_unique`) | — | — | Verrouillé (RG06 si affecté) | Code court (STD…) |
| | `name` | Char(150) | oui | = code | — | — | oui | Oui | Libellé |
| | `kind` | choix | oui | `fixed` | `fixed`, `cyclic`, `flexible` | — | oui | Verrouillé | Nature de l'horaire |
| | `cycle_weeks` | entier ≥ 0 | oui | 1 | ≥ 1 ; forcé à 1 si fixe | — | — | Verrouillé | Semaines du cycle |
| | `cycle_start` | date | non | — | lundi de référence du cycle | — | — | Verrouillé | Début du cycle |
| | `flexible_weekly_minutes` | entier | non | — | volume hebdo (flexible) | — | — | Verrouillé | Volume flexible |
| | `late_tolerance` | entier | non | — | 0–1440 ; vide = P05 | — | — | Oui | Tolérance de retard propre |
| | `is_default` | booléen | oui | faux | un seul par entité | — | — | Oui | Horaire par défaut (P04) |
| | `is_active`, `is_system`, `order` | — | oui | vrai, faux, 0 | — | — | — | Oui | Référentiel T1/T11 |
| `ScheduleDay` | `week` | entier | oui | 0 | unique (horaire, semaine, jour) | — | — | Oui | Semaine du cycle |
| | `weekday` | entier | oui | — | 0 (lundi) – 6 (dimanche) | — | — | Oui | Jour de la semaine |
| | `is_rest` (dérivé) | booléen | — | — | aucun créneau ce jour | — | — | — | Repos hebdomadaire (RG02) |
| `ScheduleSlot` | `week`, `weekday` | entier | oui | 0 | weekday ≤ 6 | — | — | Oui | Position dans le cycle |
| | `starts_at`, `ends_at` | heure | oui | — | fin ≤ début = passe minuit | — | — | Oui | Plage horaire |
| | `break_minutes` | entier | oui | 0 | < durée de la plage | — | — | Oui | Pause non travaillée |
| | `minutes` (dérivé) | entier | — | — | fin − début − pause | — | — | — | Durée de la plage (RG01) |
| `ScheduleAssignment` | `employee` | FK `hr.Employee` | oui | — | — | — | — | Non (daté) | Employé concerné |
| | `schedule` | FK `WorkSchedule` | oui | — | PROTECT | — | — | Non | Horaire affecté |
| | `starts_on`, `ends_on` | date | oui / non | — | `ends_on ≥ starts_on` ; pas de chevauchement (RG03) | — | — | Oui | Période d'effet |

**Patrons** : T1 (types d'horaire), T6 (horaire affecté = archivé/nouvelle version, jamais supprimé), T11 (horaire STD livré par `defaults.py`).

---

## 2. SD02 — Jours fériés

```mermaid
classDiagram
  class HolidayCalendar {
    +int year
    +datetime generated_at
  }
  class Holiday {
    +date date
    +str name
    +bool paid
    +bool half_day
    +bool from_pack
  }
  HolidayCalendar "1" *-- "0..n" Holiday : holidays
```

| Classe | Champ | Type | Obl. | Défaut | Contraintes | Sens. | Trad. | Modif. | Description |
|--------|-------|------|------|--------|-------------|-------|-------|--------|-------------|
| `HolidayCalendar` | `year` | entier | oui | — | unique par entité (`att_calendar_unique`) | — | — | Oui | Année du calendrier |
| | `generated_at` | datetime | non | — | — | — | — | Oui | Dernière génération automatique |
| `Holiday` | `calendar` | FK `HolidayCalendar` | non | — | CASCADE | — | — | Oui | Calendrier de l'année |
| | `date` | date | oui | — | unique par entité (`att_holiday_unique`) | — | — | Non | Date fériée |
| | `name` | Char(150) | oui | — | — | — | oui | Avant clôture | Nom du férié |
| | `paid` | booléen | oui | vrai | — | — | — | Avant clôture | Chômé et payé |
| | `half_day` | booléen | oui | faux | — | — | — | Avant clôture | Demi-journée (après-midi) |
| | `from_pack` | booléen | oui | faux | non éditable | — | — | Non | Issu du pack pays |

**Événement** : toute écriture émet `attendance.holiday_changed` (consommé par 10 Calendrier).

---

## 3. SD03–SD04 — Pointage, journée, anomalies, corrections

```mermaid
classDiagram
  class Punch {
    +datetime at
    +date day
    +str direction
    +str source
    +str note
    +datetime cancelled_at
    +str cancel_reason
  }
  class AttendanceDay {
    +date date
    +str status
    +int planned_minutes
    +int worked_minutes
    +int absence_minutes
    +int late_minutes
    +int early_minutes
    +int overtime_minutes
    +int night_minutes
    +bool is_holiday
    +bool is_sunday
    +bool late_accepted
  }
  class Anomaly {
    +date date
    +str kind
    +str status
    +int minutes
    +str resolution
    +datetime resolved_at
  }
  class Correction {
    +date date
    +str kind
    +json before
    +json after
    +str reason
  }
  Punch "0..n" --> AttendanceDay : calcule
  AttendanceDay "1" --> "0..n" Anomaly : constate
  Correction "1" --> AttendanceDay : corrige
```

| Classe | Champ | Type | Obl. | Défaut | Contraintes | Sens. | Trad. | Modif. | Description |
|--------|-------|------|------|--------|-------------|-------|-------|--------|-------------|
| `Punch` | `employee` | FK `hr.Employee` | oui | — | — | — | — | Non | Employé |
| | `at` | datetime | oui | — | heure serveur ; fuseau local | — | — | Non | Horodatage |
| | `day` | date | oui | — | jour d'attribution (date locale de `at`, ou jour de début avant minuit) | — | — | Non | Journée de présence |
| | `direction` | choix | oui | — | `in`, `out` | — | oui | Non | Sens |
| | `source` | choix | oui | `web` | `web`, `manual`, `import`, `device` | — | oui | Non | Origine |
| | `note` | Char(255) | non | `""` | obligatoire si source `manual` (RG10) | — | — | Non | Motif |
| | `cancelled_at`, `cancel_reason` | datetime, Char(255) | non | — | motif obligatoire à l'annulation | — | — | Non | Annulation tracée |
| `AttendanceDay` | `employee`, `date` | FK + date | oui | — | unique (`att_day_unique`) | — | — | — | Clé fonctionnelle |
| | `status` | choix | oui | — | `present`, `justified`, `absent`, `rest`, `holiday`, `incomplete`, `suspended`, `future` | — | oui | calculé | Statut du jour |
| | `planned_minutes` | entier | oui | 0 | calculé (RG04, RG05, RG07) | — | — | calculé | Temps prévu |
| | `worked_minutes` | entier | oui | 0 | arrondi P08 (RG13) | — | — | calculé | Temps réalisé |
| | `absence_minutes` | entier | oui | 0 | couvert par une absence approuvée | — | — | calculé | Absence justifiée |
| | `late_minutes`, `early_minutes` | entier | oui | 0 | RG12 | — | — | calculé | Retard / départ anticipé |
| | `overtime_minutes`, `night_minutes` | entier | oui | 0 | RG15, RG16 | — | — | calculé | Heures sup. / de nuit |
| | `absence_type` | FK `AbsenceType` | non | — | PROTECT | — | oui | calculé | Type d'absence couvrant |
| | `is_holiday`, `is_sunday`, `late_accepted` | booléen | oui | faux | — | — | — | Oui (`late_accepted`) | Indicateurs |
| `Anomaly` | `employee`, `date`, `kind` | FK, date, choix | oui | — | unique (`att_anomaly_unique`) ; kinds : `missing_punch`, `late`, `early`, `absent`, `no_rest` | — | oui | calculé | Écart constaté |
| | `status` | choix | oui | `open` | `open`, `resolved`, `dismissed` | — | oui | Oui | État |
| | `minutes` | entier | oui | 0 | — | — | — | Oui | Écart en minutes |
| | `resolution` | Char(255) | non | `""` | obligatoire si `dismissed` | — | — | Oui | Motif de traitement |
| | `resolved_by`, `resolved_at` | FK user, datetime | non | — | — | — | — | Oui | Auteur / date |
| `Correction` | `employee`, `date` | FK, date | oui | — | — | — | — | Non | Jour corrigé |
| | `kind` | Char(30) | oui | — | `punch_added`, `punch_cancelled`, `day_adjusted`, `late_accepted`, `dismissed` | — | — | Non | Nature |
| | `before`, `after` | JSON | non | `{}` | valeurs avant / après (RG17) | — | — | Non | Trace |
| | `reason` | Char(255) | oui | — | obligatoire (RG10) | — | oui | Non | Motif |

**Patrons** : T4 (correction tracée, immuable), T10 (cloisonnement par entité).

---

## 4. SD05–SD06 — Types d'absence, règles d'acquisition, soldes

```mermaid
classDiagram
  class AbsenceType {
    +str code
    +str name
    +str color
    +str unit
    +bool paid
    +bool deducts_balance
    +bool requires_attachment
    +int attachment_days
    +int notice_days
    +int max_per_request
    +int annual_cap
    +str sex
    +bool confidential
    +bool counts_as_service
    +bool calendar_days
    +bool requires_hr_approval
    +bool protected
  }
  class AccrualRule {
    +str code
    +str name
    +decimal days_per_month
    +str contract_kind
    +int min_seniority_months
    +decimal bonus_days
    +int bonus_every_years
    +int min_children
    +str sex
    +int max_age
    +decimal annual_cap
  }
  class LeaveBalance {
    +date period_start
    +date period_end
    +available() decimal
    +pending() decimal
  }
  class BalanceMovement {
    +str kind
    +decimal days
    +date on
    +str reason
    +str key
    +bool approved
  }
  AbsenceType "1" <-- "0..n" AccrualRule : accrual_rules
  AbsenceType "1" <-- "0..n" LeaveBalance : balances
  LeaveBalance "1" *-- "0..n" BalanceMovement : movements
```

| Classe | Champ | Type | Obl. | Défaut | Contraintes | Sens. | Trad. | Modif. | Description |
|--------|-------|------|------|--------|-------------|-------|-------|--------|-------------|
| `AbsenceType` | `code` | Char(30) | oui | — | unique par entité (`att_absencetype_code_unique`) | — | — | Verrouillé (RG06 si utilisé) | Code (CP, MAL…) |
| | `name`, `color` | Char(150), Char(7) | oui | `#2563eb` | couleur hex | — | oui | Oui | Libellé, couleur |
| | `unit` | choix | oui | `day` | `day`, `half_day`, `hour` | — | oui | Verrouillé | Unité de décompte |
| | `paid` | booléen | oui | vrai | — | — | — | Oui | Absence payée |
| | `deducts_balance` | booléen | oui | faux | — | — | — | Verrouillé | Déduite d'un solde |
| | `requires_attachment` | booléen | oui | faux | — | — | — | Oui | Justificatif exigé (T12) |
| | `attachment_days` | entier | oui | 0 | 0–365 | — | — | Oui | Délai du justificatif |
| | `notice_days` | entier | oui | 0 | 0–365 | — | — | Oui | Délai de prévenance |
| | `max_per_request`, `annual_cap` | entier | non | — | ≥ 1 | — | — | Oui | Plafonds |
| | `sex` | Char(1) | non | `""` | `""`, `1`, `2` (ISO 5218) | — | — | Oui | Réservé à un sexe |
| | `confidential` | booléen | oui | faux | motif masqué (RG21) | — | — | Oui | Motif confidentiel |
| | `counts_as_service` | booléen | oui | vrai | — | — | — | Oui | Compte comme service effectif |
| | `calendar_days` | booléen | oui | faux | jours calendaires vs ouvrables (RG23) | — | — | Oui | Mode de décompte |
| | `requires_hr_approval` | booléen | oui | faux | — | — | — | Oui | Niveau 2 RH |
| | `protected` | booléen | oui | faux | lié à une suspension `hr` | — | — | Oui | Type protégé |
| `AccrualRule` | `absence_type` | FK `AbsenceType` | oui | — | PROTECT | — | oui | Oui | Type à solde |
| | `code`, `name` | Char(30), Char(150) | non | `""` | code unique par entité si non vide | — | oui | Oui | Identification |
| | `days_per_month` | décimal(5,2) | oui | 0 | ≥ 0 | — | — | Oui | Taux d'acquisition |
| | `contract_kind` | Char(16) | non | `""` | type de contrat `hr` | — | — | Oui | Condition contrat |
| | `min_seniority_months` | entier | oui | 0 | ≥ 0 | — | — | Oui | Ancienneté minimale |
| | `bonus_days`, `bonus_every_years`, `min_children` | — | oui | 0 | ≥ 0 | — | — | Oui | Bonus ancienneté / enfants |
| | `sex`, `max_age` | Char(1), entier | non | — | ISO 5218 ; âge max | — | — | Oui | Conditions (mères) |
| | `annual_cap` | décimal(5,2) | non | — | ≥ 0 | — | — | Oui | Plafond annuel |
| | `is_active`, `is_system` | booléen | oui | vrai, faux | — | — | — | Oui | Référentiel |
| `LeaveBalance` | `employee` | FK `hr.Employee` | oui | — | — | — | — | Non | Employé |
| | `absence_type` | FK `AbsenceType` | oui | — | PROTECT | — | oui | Non | Compteur |
| | `period_start`, `period_end` | date | oui | — | unique (employé, type, début) ; `end ≥ start` | — | — | Non | Période de référence (P12) |
| | `available()` (dérivé) | décimal | — | — | acquis + reports + ajustements − pris − en attente (RG22) | — | — | — | Disponible |
| `BalanceMovement` | `balance` | FK `LeaveBalance` | oui | — | CASCADE | — | — | Non | Compteur |
| | `kind` | choix | oui | — | `initial`, `accrual`, `taken`, `returned`, `carry`, `expiry`, `adjust`, `banked` | — | oui | Non | Nature (T4) |
| | `days` | décimal(7,2) | oui | — | signé (négatif pour prise/expiration) | — | — | Non | Quantité jours ou heures |
| | `on` | date | oui | — | date d'effet | — | — | Non | Date |
| | `reason` | Char(255) | non | `""` | obligatoire pour `adjust` | — | oui | Non | Motif |
| | `key` | Char(60) | non | `""` | unique par solde si non vide (`att_movement_key_unique`) | — | — | Non | Clé d'idempotence |
| | `request` | FK `LeaveRequest` | non | — | SET_NULL | — | — | Non | Demande liée |
| | `approved`, `approved_by` | booléen, FK user | oui / non | vrai | — | — | — | Non | Validation (RG28) |

**Patrons** : T1 (types configurés), T4 (mouvements immuables), T11 (12 types et 2 règles livrés par le pack).

---

## 5. SD07 — Heures supplémentaires

```mermaid
classDiagram
  class OvertimeRule {
    +str code
    +str name
    +str kind
    +int from_weekly_hours
  }
  class OvertimeEntry {
    +date date
    +int minutes
    +str status
    +datetime decided_at
    +str note
  }
  OvertimeRule "1" <-- "0..n" OvertimeEntry : rule
```

| Classe | Champ | Type | Obl. | Défaut | Contraintes | Sens. | Trad. | Modif. | Description |
|--------|-------|------|------|--------|-------------|-------|-------|--------|-------------|
| `OvertimeRule` | `code` | Char(30) | oui | — | unique par entité (`att_overtime_code_unique`) | — | — | Verrouillé | HS1, HS2, HSN… |
| | `name` | Char(150) | oui | — | — | — | oui | Oui | Libellé |
| | `kind` | choix | oui | `day` | `day`, `night`, `sunday`, `holiday` | — | oui | Oui | Catégorie |
| | `from_weekly_hours` | entier | non | — | heure de la semaine à partir de laquelle la tranche s'applique | — | — | Oui | Seuil hebdomadaire (tranches jour) |
| | `is_active`, `is_system`, `order` | — | oui | vrai, faux, 0 | — | — | — | Oui | Référentiel |
| `OvertimeEntry` | `employee`, `date`, `rule` | FK, date, FK | oui | — | unique (`att_overtime_unique`) | — | oui | Non | Clé fonctionnelle |
| | `minutes` | entier | oui | — | > 0 | — | — | Avant approbation (système) | Minutes de la tranche |
| | `status` | choix | oui | `proposed` | `proposed`, `approved`, `rejected`, `banked` | — | oui | Transitions contrôlées | État |
| | `decided_by`, `decided_at` | FK user, datetime | non | — | — | — | — | Oui | Décision |
| | `note` | Char(255) | non | `""` | motif si rejet | — | oui | Oui | Commentaire |

---

## 6. SD08 — Demandes d'absence, justificatifs, délégation

```mermaid
classDiagram
  class LeaveRequest {
    +str number
    +date starts_on
    +bool start_afternoon
    +date ends_on
    +bool end_morning
    +decimal hours
    +decimal days
    +str reason
    +str status
    +datetime submitted_at
    +str decision_note
    +str attachment_name
    +str collective_key
  }
  class LeaveAttachment {
    +file file
    +str name
    +str content_type
    +int size
    +bool confidential
  }
  class ApprovalDelegation {
    +date starts_on
    +date ends_on
  }
  LeaveRequest "1" *-- "0..n" LeaveAttachment : attachments
  LeaveRequest "1" --> "0..n" BalanceMovement : movements
```

| Classe | Champ | Type | Obl. | Défaut | Contraintes | Sens. | Trad. | Modif. | Description |
|--------|-------|------|------|--------|-------------|-------|-------|--------|-------------|
| `LeaveRequest` | `number` | Char(40) | non | `""` | séquence `attendance_leave` P01, sans trou | — | — | Non | Numéro de demande |
| | `employee` | FK `hr.Employee` | oui | — | — | — | — | Non | Demandeur |
| | `absence_type` | FK `AbsenceType` | oui | — | PROTECT | — | oui | Brouillon | Type d'absence |
| | `starts_on`, `ends_on` | date | oui | — | `ends_on ≥ starts_on` ; pas de chevauchement (RG20) | — | — | Brouillon / F11 | Dates |
| | `start_afternoon`, `end_morning` | booléen | oui | faux | demi-journées | — | — | Brouillon | Bornes demi-jour |
| | `hours` | décimal(6,2) | non | — | types horaires | — | — | Brouillon | Heures demandées |
| | `days` | décimal(6,2) | oui | 0 | > 0 à la soumission (RG23) | — | — | calculé | Jours décomptés |
| | `reason` | texte | non | `""` | obligatoire si type confidentiel ou motif exigé | **oui si type confidentiel (RG21)** | oui | Brouillon | Motif |
| | `status` | choix | oui | `draft` | `draft`, `submitted`, `manager_ok`, `approved`, `rejected`, `cancel_req`, `cancelled` | — | oui | Transitions (05) | État |
| | `submitted_at` | datetime | non | — | — | — | — | Non | Date de soumission |
| | `manager_by/at`, `hr_by/at` | FK user, datetime | non | — | — | — | — | Non | Décisions des niveaux |
| | `decision_note` | Char(255) | non | `""` | obligatoire si refus | — | oui | Non | Motif de décision |
| | `attachment`, `attachment_name` | fichier, Char(255) | non | `""` | T12, types et taille P32/P31 | **oui (RG21)** | — | Avant clôture | Justificatif principal |
| | `collective_key` | Char(40) | non | `""` | F18 : même clé pour une absence collective | — | — | Non | Regroupement |
| `LeaveAttachment` | `request` | FK `LeaveRequest` | oui | — | CASCADE | — | — | Non | Demande |
| | `file` | fichier | oui | — | stockage privé (`attendance/justifications/%Y/%m`) | **oui** | — | Non | Pièce |
| | `name` | Char(255) | oui | — | nom d'origine | **oui** | — | Non | Nom affiché |
| | `content_type`, `size` | Char(100), entier | non | `""`, 0 | taille ≤ P31 | — | — | Non | Métadonnées |
| | `confidential` | booléen | oui | faux | hérité du type | — | — | Non | Pièce confidentielle |
| | `uploaded_at` | datetime | auto | — | — | — | — | Non | Date de dépôt |
| `ApprovalDelegation` | `delegator` | FK user | oui | — | ≠ délégataire | — | — | Non | Responsable qui délègue |
| | `delegate` | FK user | oui | — | même entité | — | — | Non | Délégué |
| | `starts_on`, `ends_on` | date | oui | — | `ends_on ≥ starts_on` ; pas de chevauchement vers deux délégués | — | — | Oui | Période |

**Patrons** : T12 (justificatifs protégés), T4 (mouvements), T10 (cloisonnement).

---

## 7. SD09 — Périodes, feuilles de temps, régularisations, alertes

```mermaid
classDiagram
  class AttendancePeriod {
    +date starts_on
    +date ends_on
    +str status
    +datetime closed_at
    +str reopen_reason
  }
  class Timesheet {
    +str status
    +json totals
    +datetime employee_at
    +datetime validated_at
    +str forced_reason
  }
  class Regularization {
    +date about_date
    +str kind
    +int minutes
    +decimal days
    +str reason
  }
  class AlertSent {
    +str kind
    +str object_id
    +str key
  }
  AttendancePeriod "1" *-- "0..n" Timesheet : timesheets
  AttendancePeriod "1" <-- "0..n" Regularization : regularizations
```

| Classe | Champ | Type | Obl. | Défaut | Contraintes | Sens. | Trad. | Modif. | Description |
|--------|-------|------|------|--------|-------------|-------|-------|--------|-------------|
| `AttendancePeriod` | `starts_on`, `ends_on` | date | oui | — | unique (entité, début) (`att_period_unique`) ; pas de chevauchement | — | — | Non | Bornes |
| | `status` | choix | oui | `open` | `open`, `closed` | — | oui | Transitions (05) | État |
| | `closed_at`, `closed_by` | datetime, FK user | non | — | — | — | — | Non | Clôture |
| | `reopen_reason` | Char(255) | non | `""` | obligatoire à la réouverture | — | oui | Non | Motif de réouverture |
| `Timesheet` | `period`, `employee` | FK, FK | oui | — | unique (`att_timesheet_unique`) | — | — | Non | Clé fonctionnelle |
| | `status` | choix | oui | `draft` | `draft`, `employee_ok`, `validated` | — | oui | Transitions (05) | État |
| | `totals` | JSON | non | `{}` | jours prévus, travaillés, absences par type, retards, heures sup. | — | — | Recalculé | Récapitulatif |
| | `employee_at`, `validated_at` | datetime | non | — | — | — | — | Non | Validations |
| | `validated_by` | FK user | non | — | — | — | — | Non | Responsable validateur |
| | `forced_reason` | Char(255) | non | `""` | obligatoire si validée avec anomalie | — | oui | Non | Forçage motivé |
| `Regularization` | `employee`, `period` | FK, FK | oui | — | PROTECT sur `period` | — | — | Non | Employé et période porteuse |
| | `about_date` | date | oui | — | jour clôturé concerné | — | — | Non | Jour régularisé |
| | `kind` | Char(30) | oui | — | `day_adjusted`, `punch_added`, `leave_granted`… | — | oui | Non | Nature |
| | `minutes`, `days` | entier, décimal(6,2) | oui | 0 | signés (+/−) | — | — | Non | Impact |
| | `reason` | Char(255) | oui | — | obligatoire | — | oui | Non | Motif |
| `AlertSent` | `kind`, `object_id`, `key` | Char(30), Char(64), Char(40) | oui | — | unique (`att_alert_unique`) | — | — | Non | Idempotence des alertes |

---

## 8. Synthèse des patrons T1–T12

| Patron | Application dans le module |
|--------|----------------------------|
| T1 Type configurable | `AbsenceType` porte le comportement d'une absence ; `WorkSchedule.kind` (fixe/cyclique/flexible) ; `OvertimeRule.kind` |
| T2 Champs personnalisés | Non retenu (docs/01b D03) : les types d'absence suffisent |
| T3 Devises / unités | Aucun montant ; durées en minutes, jours en décimal (demi-journées) |
| T4 Mouvements tracés | `BalanceMovement` immuable ; `Correction` avant/après ; `OvertimeEntry` |
| T5 Séquences | `attendance_leave` (P01, annuelle, sans trou) |
| T6 Garde-fous de suppression | `guards.py` : horaire affecté, type utilisé, règle utilisée, férié d'une période clôturée ; pointage jamais supprimé |
| T7 Pièces jointes | `LeaveAttachment` + `LeaveRequest.attachment` (T12) |
| T8 Import / export | `services/import_export.py` (CSV, ICS) avec simulation |
| T9 Rapports | `services/reports.py` R01–R10 |
| T10 Cloisonnement | `entity` sur chaque classe, filtres `filter_queryset` / `visible_*` |
| T11 Valeurs par défaut idempotentes | `defaults.py` (horaire STD, 12 types, règles, fériés) |
| T12 Fichiers protégés | justificatifs hors média public, servis par endpoint contrôlé |
