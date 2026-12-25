# 33 Présences et congés — 03 Configuration

> Réécrit le 21/12/2026 à partir de `omni_manifest.yaml` (source de vérité). Les codes P02 et P04 de la première version ont été abandonnés : la rétro-saisie des pointages passe par le droit `attendance.manage_punches`, l'horaire par défaut est l'horaire marqué « par défaut » dans la liste des horaires.

## 3.1 Paramètres

Portée : entité (valeur du pack pays si l'entité n'a rien réglé, sinon valeur par défaut du module). Modifiables par `attendance.admin` dans **Paramètres → Présences et congés**.

| Code | Clé | Libellé | Type | Défaut | Bornes | Section | Verrouillé après usage |
|------|-----|---------|------|--------|--------|---------|------------------------|
| P01 | `numbering.request_pattern` | Format du numéro de demande d'absence | template | `CG-{YYYY}-{SEQ:5}` |  | numbering | Oui |
| P03 | `work.legal_weekly_hours` | Durée légale hebdomadaire (heures) | decimal | `40` | 1–80 | general | |
| P05 | `punch.late_tolerance` | Tolérance de retard et de départ anticipé (minutes) | integer | `10` | 0–120 | general | |
| P06 | `punch.duplicate_minutes` | Pointages en double ignorés en deçà de (minutes) | integer | `2` | 0–30 | general | |
| P07 | `punch.exempt_types` | Types d'employés dispensés de pointage (codes séparés par des virgules) | text | `` | –200 | general | |
| P08 | `compute.rounding_minutes` | Arrondi du temps réalisé (minutes) | integer | `1` | 1–30 | general | |
| P09 | `overtime.threshold_minutes` | Heures sup. comptées au-delà de (minutes par jour) | integer | `15` | 0–120 | overtime | |
| P10 | `night.range` | Plage de nuit (HH:MM-HH:MM) | text | `21:00-05:00` | –11 | overtime | |
| P11 | `accrual.min_days_per_month` | Jours de service effectif pour valider un mois (base 30 jours) | integer | `24` | 1–31 | balances | |
| P12 | `balance.reference_start_month` | Premier mois de la période de référence des soldes | integer | `1` | 1–12 | balances | |
| P13 | `balance.adjust_second_approval_days` | Ajustement de solde soumis à une seconde personne au-delà de (jours) | decimal | `5` | 0–365 | balances | |
| P14 | `balance.carry_max_days` | Report maximal en fin de période (jours) | decimal | `30` | 0–365 | balances | |
| P15 | `balance.carry_expiry_months` | Expiration des jours reportés après (mois | integer | `0` | 0–36 | balances | |
| P16 | `balance.negative_max_days` | Solde négatif autorisé jusqu'à (jours) | decimal | `0` | 0–30 | balances | |
| P17 | `privacy.keep_years` | Conservation des pointages et justificatifs (années) | integer | `5` | 1–30 | privacy | |
| P18 | `leave.notice_blocking` | Délai de prévenance bloquant (sinon avertissement) | boolean | `False` |  | leave | |
| P19 | `leave.hr_second_level` | Approbation RH en second niveau pour tous les types | boolean | `False` |  | leave | |
| P20 | `overtime.bank_enabled` | Banque d'heures (récupération des heures sup.) | boolean | `False` |  | overtime | |
| P21 | `reminders.approval_days` | Relancer l'approbateur après (jours) | integer | `2` | 1–30 | notifications | |
| P22 | `leave.notify_team` | Informer l'équipe des absences approuvées | boolean | `False` |  | notifications | |
| P23 | `attachment.max_size_mb` | Taille maximale d'un justificatif (Mo) | integer | `10` | 1–50 | leave | |
| P24 | `overtime.weekly_cap_hours` | Plafond hebdomadaire d'heures sup. (avertissement) | integer | `20` | 0–60 | overtime | |
| P25 | `overtime.bank_cap_hours` | Plafond de la banque d'heures (heures) | integer | `40` | 0–400 | overtime | |
| P26 | `timesheet.employee_validation` | Validation de la feuille de temps par l'employé | boolean | `False` |  | periods | |
| P27 | `team.absence_alert_percent` | Signaler un conflit quand l'unité est absente à plus de (%) | integer | `30` | 1–100 | leave | |
| P28 | `period.close_reminder_days` | Rappeler la clôture (jours avant la fin de la période) | integer | `3` | 1–15 | periods | |

## 3.2 Listes de valeurs (écran **Présences et congés → Configuration**)

| Liste | Valeurs livrées | Règles |
|-------|-----------------|--------|
| Horaires (`WorkSchedule` + créneaux) | `STD` 40 h, lundi–vendredi 08:00–17:00, pause 60 min | Un seul horaire par défaut (C01) ; cycles de 1 à 4 semaines ; horaire flexible = volume hebdomadaire sans créneaux |
| Jours fériés (`Holiday`) | Générés depuis le pack pays (fixes et mobiles) | Ceux du pack ne se suppriment pas, les ajouts manuels si |
| Types d'absence (`AbsenceType`) | Pack CM : CP, MAL, MAT, PAT, évènements familiaux, ANP, formation… ; sinon CP, MAL, ANP | RG06 : unité, décompte, rémunération, ancienneté et jours calendaires verrouillés dès qu'un type est utilisé ; archivage au lieu de suppression |
| Règles d'acquisition (`AccrualRule`) | Pack CM : 1,5 j/mois, majorations d'ancienneté, mères de famille | Plafond annuel facultatif |
| Règles d'heures sup. (`OvertimeRule`) | Pack CM : paliers de majoration, nuit, repos, férié | Les taux servent à la paie (module 32), jamais calculés ici |

## 3.3 Séquence

| Séquence | Gabarit | Remise à zéro | Sans trou |
|----------|---------|---------------|-----------|
| `leave_request` | P01 `CG-{YYYY}-{SEQ:5}` | Annuelle | Non (un brouillon abandonné ne consomme pas de numéro : le numéro est donné à la soumission) |

## 3.6 Contrôles « module configuré »

| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Un horaire actif marqué par défaut | Oui |
| C02 | Au moins un type d'absence actif | Oui |
| C03 | Jours fériés de l'année en cours générés | Non |
| C04 | Au moins une règle d'acquisition active | Non |
| C05 | Données pays présentes (pack) | Non |

## 3.10 Valeurs par défaut

`defaults.install(entity_id)` (commande `attendance_defaults`, bouton « Installer les valeurs par défaut ») crée les types, règles, l'horaire `STD` et les fériés de l'année. Idempotent : ne crée que ce qui manque, n'écrase rien, renvoie les compteurs.

## 3.11 Postes livrés

| Poste | Droits |
|-------|--------|
| Responsable hiérarchique | view, manage_punches, correct, approve, request_for_others, report (périmètre : son unité) |
| Gestionnaire RH | + approve_hr, view_confidential, adjust_balance, close_period, import_data |
| Responsable RH | tous sauf admin |
| Administrateur du module | view, manage_reference, report, import_data, admin |

Chacun pointe et demande ses absences sans aucun droit : son propre dossier est toujours accessible.

## 3.8 Pack pays (CM)

`country_packs/cm/attendance.py` : paramètres, types d'absence, règles d'acquisition et d'heures sup., fériés fixes et mobiles. Les valeurs marquées **VERIFY** (durées légales, taux) sont à faire confirmer par un juriste avant la mise en production.
