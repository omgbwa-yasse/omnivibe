# 33 Présences et congés — Étape 5 : cycles de vie et transitions

Statut : **implémenté** (21/12/2026). Précédent : `04-activites.md`. Chaque état porte son nom technique (valeur stockée). Toute transition non listée est **interdite** et refusée par le service (erreur 422 avec message traduit). Les transitions sont exposées en actions d'API (`POST /api/v1/attendance/.../<id>/<action>`).

---

## 1. Demande d'absence — `LeaveRequest.status`

```mermaid
stateDiagram-v2
  [*] --> draft : créer (F09)
  draft --> submitted : soumettre (numéro P01, N01)
  draft --> [*] : supprimer (brouillon seulement)
  submitted --> manager_ok : approuver niveau 1 (responsable ou délégué)
  submitted --> approved : approuver quand aucun responsable ou niveau 2 non requis
  submitted --> rejected : refuser (motif obligatoire) ou refus automatique
  submitted --> draft : demander une modification
  submitted --> cancelled : annuler (avant décision)
  manager_ok --> approved : approuver niveau 2 (RH)
  manager_ok --> rejected : refuser niveau 2 (motif obligatoire)
  manager_ok --> cancelled : annuler (avant décision)
  approved --> cancel_req : demander l'annulation (non commencée)
  approved --> approved : retour anticipé (date de fin raccourcie)
  approved --> cancelled : annuler (retour anticipé accepté / annulation)
  cancel_req --> cancelled : accepter l'annulation (jours rendus)
  cancel_req --> approved : refuser l'annulation
  approved --> [*]
  rejected --> [*]
  cancelled --> [*]
```

| De | Vers | Action | Acteur | Garde / règle | Effet |
|----|------|--------|--------|---------------|-------|
| — | `draft` | créer | employé, RH pour autrui | RG20–RG24 contrôles en brouillon | `LeaveRequest` |
| `draft` | — | supprimer | demandeur | brouillon seulement (S05) | suppression physique |
| `draft` | `submitted` | soumettre | demandeur | type actif, durée > 0, période ouverte, justificatif si exigé sans délai | numéro P01, `submitted_at`, N01, `attendance.leave_requested` |
| `submitted` | `manager_ok` | approuver (niveau 1) | responsable ou délégué (SoD2) | niveau 2 requis et responsable identifié | `manager_by/at` |
| `submitted` | `approved` | approuver | responsable / RH | aucun responsable identifié ou niveau 2 non requis | décompte solde (si `deducts_balance`), recalcul jours, `attendance.leave_approved`, N02, N04, calendrier |
| `submitted` | `rejected` | refuser | approbateur (SoD2) | motif obligatoire | `decision_note`, N02, `attendance.leave_approved` (décision) |
| `submitted` | `draft` | demander modification | approbateur | — | retour au demandeur |
| `submitted` | `cancelled` | annuler | demandeur | — | `attendance.leave_cancelled` |
| `manager_ok` | `approved` | approuver (niveau 2) | RH (`approve_hr`, SoD2) | — | décompte + recalcul + `attendance.leave_approved` |
| `manager_ok` | `rejected` | refuser (niveau 2) | RH (SoD2) | motif obligatoire | `decision_note`, N02 |
| `manager_ok` | `cancelled` | annuler | demandeur | — | `attendance.leave_cancelled` |
| `approved` | `cancel_req` | demander l'annulation | demandeur | absence non commencée | N07 |
| `cancel_req` | `cancelled` | accepter l'annulation | approbateur du circuit | — | mouvement `RETURNED`, recalcul, `attendance.leave_cancelled` |
| `cancel_req` | `approved` | refuser l'annulation | approbateur du circuit | motif | — |
| `approved` | `approved` | retour anticipé | demandeur + responsable | date de fin raccourcie | retour au prorata, recalcul |

**Transitions interdites** : `rejected → *`, `cancelled → *`, `approved → submitted/draft/rejected`, `draft → approved/manager_ok/rejected`, `submitted → approved` par le demandeur (SoD2), toute transition sur période clôturée (RG26 : `Regularization`).

---

## 2. Pointage — `Punch` (jamais supprimé)

```mermaid
stateDiagram-v2
  [*] --> active : pointer (web, manuel, import)
  active --> cancelled : annuler avec motif (RG10, SoD1)
  active --> active : recalculé (jour)
  cancelled --> [*]
```

| De | Vers | Action | Acteur | Garde | Effet |
|----|------|--------|--------|-------|-------|
| — | actif | pointer | employé / responsable / import | Période ouverte, contrat en vigueur (RG11), pas de doublon < P06 min (RG09) | `Punch`, recalcul du jour, `attendance.punched` |
| actif | annulé | annuler | responsable / RH (`manage_punches`, SoD1) | motif obligatoire | `cancelled_at`, `cancel_reason`, `Correction`, recalcul |

**Interdit** : suppression physique (`DELETE` → 405) ; modification de l'heure (une correction annule et recrée) ; pointage sur période clôturée (régularisation).

---

## 3. Délégation d'approbation — `ApprovalDelegation`

Pas de champ de statut : l'état est **dérivé des dates**.

```mermaid
stateDiagram-v2
  [*] --> planned : créer (starts_on futur)
  planned --> active : starts_on atteinte
  active --> expired : ends_on dépassée
  planned --> revoked : supprimer avant début
  active --> revoked : supprimer (motif tracé)
  expired --> [*]
```

| État | Condition | Effet |
|------|-----------|-------|
| `planned` | `today < starts_on` | inactif |
| `active` | `starts_on ≤ today ≤ ends_on` | le délégué approuve au nom du délégant (tracé : `delegator` et `delegate`) |
| `expired` | `today > ends_on` | inactif, conservé pour l'historique |
| `revoked` | supprimé | supprimé si non utilisé ; sinon la ligne reste historique |

**Interdit** : `delegate == delegator` ; `ends_on < starts_on` ; chevauchement de deux délégations du même délégant vers deux délégués différents.

---

## 4. Anomalie — `Anomaly.status`

```mermaid
stateDiagram-v2
  [*] --> open : constatée au calcul (F04)
  open --> resolved : corrigée (pointage ajouté, absence approuvée, retard accepté)
  open --> dismissed : classée sans suite (motif obligatoire)
  open --> open : montant mis à jour au recalcul
  resolved --> open : le recalcul constate de nouveau l'écart
  resolved --> [*]
  dismissed --> [*]
```

| De | Vers | Action | Acteur | Garde | Effet |
|----|------|--------|--------|-------|-------|
| — | `open` | constater | système | écart au calcul | `Anomaly` |
| `open` | `resolved` | résoudre | responsable / RH (`correct`, SoD1) | correction ou pointage | `resolution`, `resolved_by/at`, `Correction` |
| `open` | `dismissed` | classer sans suite | responsable / RH (`correct`, SoD1) | motif obligatoire | `resolution`, `resolved_by/at` |
| `open` | `resolved` | recalcul sans écart | système | — | clôture automatique |
| `resolved`/`dismissed` | `open` | correction rouverte | système | nouveau recalcul avec écart | `status = open` |

**Interdit** : traiter une anomalie sur période clôturée ; traiter sa propre anomalie (SoD1).

---

## 5. Heures supplémentaires — `OvertimeEntry.status`

```mermaid
stateDiagram-v2
  [*] --> proposed : calcul du jour (F04/F14)
  proposed --> approved : approuver (responsable, SoD2)
  proposed --> rejected : rejeter (motif)
  proposed --> banked : convertir en récupération (P20, P25)
  proposed --> proposed : minutes mises à jour au recalcul
  proposed --> [*] : écart disparu au recalcul
  approved --> [*]
  rejected --> [*]
  banked --> [*]
```

| De | Vers | Action | Acteur | Garde | Effet |
|----|------|--------|--------|-------|-------|
| — | `proposed` | proposer | système | écart > P09 | `OvertimeEntry` |
| `proposed` | `approved` | approuver | responsable (`approve_overtime`, SoD2) | plafonds P24/P29 non bloquants | `decided_by/at`, transmise à 32 |
| `proposed` | `rejected` | rejeter | responsable | motif | `decided_by/at`, non transmise (RG29) |
| `proposed` | `banked` | verser en récupération | responsable / RH | P20 activé, P25 non dépassé, type `REC` à solde | `BANKED`, mouvement `BANKED` |
| `proposed` | — | supprimer | système | recalcul sans écart | suppression (brouillon système) |

**Interdit** : approuver sa propre entrée (SoD2) ; modifier une entrée `approved`, `rejected` ou `banked` (nouvelle entrée ou régularisation).

---

## 6. Feuille de temps — `Timesheet.status`

```mermaid
stateDiagram-v2
  [*] --> draft : générée (tâche mensuelle)
  draft --> employee_ok : valider (employé, si P26)
  draft --> validated : valider (responsable ; P26 = non)
  employee_ok --> validated : valider (responsable)
  employee_ok --> draft : renvoyer à l'employé (responsable)
  draft --> draft : recalculée (jours modifiés)
  validated --> [*]
```

| De | Vers | Action | Acteur | Garde | Effet |
|----|------|--------|--------|-------|-------|
| — | `draft` | générer | système | période ouverte | `Timesheet` avec totaux |
| `draft` | `employee_ok` | valider | employé | P26 = oui, aucune anomalie ouverte (RG25) | `employee_at` |
| `draft` | `validated` | valider | responsable | P26 = non ou forcé (motif) ; RG25 | `validated_by/at` |
| `employee_ok` | `validated` | valider | responsable | RG25 | `validated_by/at` |
| `employee_ok` | `draft` | renvoyer | responsable | — | `employee_at = null` |
| `draft` | `draft` | recalculer | système | période ouverte | `totals` recalculés |

**Interdit** : valider avec une anomalie ouverte sans motif de forçage (RG25) ; modifier une feuille validée d'une période clôturée.

---

## 7. Période de présence — `AttendancePeriod.status`

```mermaid
stateDiagram-v2
  [*] --> open : ouverture (tâche mensuelle ou manuelle)
  open --> closed : clôturer (contrôles, verrouillage)
  closed --> open : rouvrir (droit reopen, motif, paie non validée)
  closed --> closed : régularisation rattachée
```

| De | Vers | Action | Acteur | Garde | Effet |
|----|------|--------|--------|-------|-------|
| — | `open` | ouvrir | RH / système | pas de période qui chevauche | `AttendancePeriod` |
| `open` | `closed` | clôturer | RH (`manage_period`) | aucune anomalie ouverte non classée ; feuilles validées ou forcées avec motif ; paie non clôturée bloquante | `closed_at/by`, verrouillage, `attendance.period_closed`, N12 |
| `closed` | `open` | rouvrir | Responsable RH (`reopen`) | motif obligatoire ; paie de la période non validée (32) | `reopen_reason`, trace d'audit |

**Interdit** : pointage, correction, absence ou recalcul modifiant un jour d'une période `closed` (RG26) ; suppression d'une période ; clôture avec anomalie ouverte (sauf classement) ; clôture si la paie de la période est validée (32).

---

## 8. Régularisation — `Regularization`

Objet **immuable** porté par la première période ouverte postérieure à la date concernée.

```mermaid
stateDiagram-v2
  [*] --> recorded : corriger un jour clôturé (RG26)
  recorded --> carried : rattachée à la période ouverte suivante
  carried --> [*] : clôture de la période porteuse (incluse dans period_closed)
```

| De | Vers | Action | Acteur | Garde | Effet |
|----|------|--------|--------|-------|-------|
| — | `recorded` | corriger un jour clôturé | RH (`correct`) | la date est dans une période `closed` ; une période ouverte suivante existe | `Regularization` (+ minutes / jours, motif) |
| `recorded` | `carried` | clôture de la période porteuse | RH | — | incluse dans la charge utile `attendance.period_closed` |

**Interdit** : modifier ou supprimer une régularisation ; en créer sans période ouverte suivante.

---

## 9. Solde et mouvements — `LeaveBalance` / `BalanceMovement`

Le solde n'a pas d'état : sa valeur est la **somme de ses mouvements**. Les mouvements sont **immuables** (pattern T4).

| Mouvement (`kind`) | Origine | Signe | Clé d'idempotence |
|--------------------|---------|-------|-------------------|
| `initial` | import des soldes initiaux (F20) | + | `initial:{type}:{period}` |
| `accrual` | tâche mensuelle (F07) | + | `accrual:{type}:{YYYY-MM}` |
| `taken` | demande approuvée (F10) | − | `taken:{request_id}` |
| `returned` | annulation / retour anticipé (F11) | + | `returned:{request_id}:{seq}` |
| `carry` | fin de période (F08, RG27) | + | `carry:{from_period}:{to_period}` |
| `expiry` | fin d'expiration du report (P15) | − | `expiry:{carry_id}` |
| `adjust` | ajustement manuel motivé (RG28) | ± | `adjust:{uuid}` |
| `banked` | heures sup. versées en récupération (F15) | + | `banked:{entry_id}` |

**Interdit** : modifier ou supprimer un mouvement (une erreur se corrige par un mouvement inverse motivé) ; rendre un solde inférieur à −P16 (RG22) ; ajustement > P13 par son propre auteur (SoD3).

---

## 10. Journal des alertes — `AlertSent`

Objet technique sans transition : créé une seule fois par `(kind, object_id, key)` ; garantit l'idempotence des notifications planifiées N03, N05, N06, N08, N09, N10, N11.

---

## 11. Récapitulatif des actions d'API

| Objet | Endpoint | Actions |
|-------|----------|---------|
| `LeaveRequest` | `/api/v1/attendance/requests` | `submit`, `approve`, `reject`, `modify`, `cancel`, `request-cancel`, `accept-cancel`, `refuse-cancel`, `return-early`, `attachments` |
| `Punch` | `/api/v1/attendance/punches` | `manual`, `cancel` |
| `Anomaly` | `/api/v1/attendance/anomalies` | `resolve`, `dismiss`, `fix` |
| `OvertimeEntry` | `/api/v1/attendance/overtime` | `approve`, `reject`, `bank` |
| `Timesheet` | `/api/v1/attendance/timesheets` | `validate`, `employee-validate`, `send-back`, `pdf` |
| `AttendancePeriod` | `/api/v1/attendance/periods` | `close`, `reopen`, `timesheets`, `regularize` |
| `LeaveBalance` | `/api/v1/attendance/balances` | `adjust`, `movements` |
| `ApprovalDelegation` | `/api/v1/attendance/delegations` | création, suppression |
