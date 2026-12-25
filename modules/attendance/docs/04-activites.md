# 33 Présences et congés — Étape 4 : activités et processus

Statut : **implémenté** (21/12/2026). Précédent : `03-configuration.md`. Codes `F`/`RG`/`P` : `02-fonctionnalites.md`, `03-configuration.md`.

Chaque processus décrit un couloir par acteur (Employé, Responsable, Gestionnaire RH, Administrateur, Système). Les activités sont numérotées `A01…` et reprises dans la matrice de traçabilité (`07-tracabilite.md`).

---

## 1. Horaires et affectations (SD01 — F01, F01.1)

```mermaid
flowchart TD
  subgraph Admin[Administrateur]
    A01[A01 Créer un horaire<br/>code, nature, jours, plages]
    A02{A02 Au moins un jour de repos ?<br/>RG02}
    A03[A03 Enregistrer : durée hebdo = somme plages − pauses<br/>RG01]
    A14[A14 Dupliquer ou archiver]
  end
  subgraph HR[Gestionnaire RH / Responsable]
    A04[A04 Choisir employé ou unité]
    A05[A05 Choisir horaire et dates]
    A06{A06 Chevauchement ?<br/>RG03}
    A07[A07 Clore l'affectation précédente au jour d'avant]
    A08[A08 Créer l'affectation]
    A10[A11 Sans affectation : horaire par défaut P04<br/>ajusté au weekly_hours du contrat RG04]
  end
  subgraph Sys[Système]
    A12[A12 Calcul du jour : quart publié 78 prioritaire RG05<br/>sinon horaire du jour]
    A13{A13 Horaire déjà affecté ?<br/>RG06}
  end
  A01 --> A02
  A02 -- non --> A01
  A02 -- oui --> A03 --> A04 --> A05 --> A06
  A06 -- oui, commence avant --> A07 --> A08
  A06 -- oui, commence après --> A05
  A06 -- non --> A08
  A03 --> A13
  A13 -- oui --> A14
  A13 -- non --> A14
  A08 --> A12
  A10 --> A12
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| A01 | Définir un horaire | Administrateur | F01 | RG01, RG02 | P03 | code, nature, plages | `WorkSchedule` + `ScheduleDay` + `ScheduleSlot` | — |
| A03 | Enregistrer un horaire | Administrateur | F01 | RG01, RG02 | P03 | plages validées | durée hebdomadaire calculée | — |
| A04–A08 | Affecter un horaire | Gestionnaire RH / Responsable | F01.1 | RG03 | — | employé ou unité, horaire, dates | `ScheduleAssignment` | — |
| A10 | Résoudre l'horaire d'un jour | Système | F01.1, F04 | RG04, RG05 | P04 | date, contrat `hr`, quart 78 | plages prévues | — |
| A14 | Dupliquer / archiver | Administrateur | F01 | RG06 | — | horaire | nouvel horaire daté ou inactif | — |

**États** : un horaire affecté ne change plus (RG06) ; seule une nouvelle version datée est créée.

---

## 2. Jours fériés (SD02 — F02)

```mermaid
flowchart TD
  subgraph Sys[Système / tâche annuelle]
    B01[B02 Générer l'année N<br/>fériés fixes du pack]
    B02[B03 Appliquer la règle du dimanche RG08<br/>selon pack]
  end
  subgraph Admin[Administrateur]
    B04[B04 Saisir un férié mobile<br/>ou importer CSV / ICS]
    B05[B05 Modifier / supprimer<br/>si période non clôturée]
    B06[B06 Copier l'année N vers N+1]
    B07[B07 Alerte N10 au 1er décembre :<br/>fériés mobiles manquants]
  end
  subgraph Consumer[Consommateurs]
    B08[B08 10 Calendrier affiche le férié]
    B09[B09 Calcul du jour : férié chômé = 0 h prévue RG07]
  end
  B01 --> B02 --> B08
  B02 --> B09
  B01 -. événement .-> B08
  B04 --> B08 --> B09
  B05 --> B08
  B06 --> B08
  B04 --> B07
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| B01 | Générer les fériés fixes d'une année | Système / Admin | F02 | RG08 | pack | année, entité | `HolidayCalendar`, `Holiday` | `attendance.holiday_changed` |
| B04 | Saisir ou importer un férié mobile | Administrateur | F02, F20 | — | — | date, nom, chômé | `Holiday` | `attendance.holiday_changed` |
| B05 | Modifier / supprimer un férié | Administrateur | F02 | — | — | férié | férié modifié | `attendance.holiday_changed` |
| B06 | Copier une année | Administrateur | F02 | — | — | années source/cible | fériés dupliqués | `attendance.holiday_changed` |
| B07 | Alerte fériés mobiles | Système | F02 | — | — | liste pack, fériés saisis | notification N10 | `attendance.alert` |

---

## 3. Pointage et calcul du jour (SD03, SD04 — F03–F05)

```mermaid
flowchart TD
  subgraph Emp[Employé]
    C01[C01 Cliquer Entrée / Sortie]
  end
  subgraph Mgr[Responsable / Gestionnaire RH]
    C02[C02 Saisir un pointage manuel<br/>motif obligatoire RG10]
    C03[C03 Importer un CSV<br/>simulation puis import]
    C04[C04 Traiter une anomalie<br/>ajouter pointage, justifier, accepter retard,<br/>classer sans suite F05]
  end
  subgraph Sys[Système]
    C05{C05 Période ouverte ?<br/>RG11, RG26}
    C06{C06 Contrat en vigueur ?<br/>RG11}
    C07{C07 Doublon &lt; P06 min ?<br/>RG09}
    C08[C08 Enregistrer Punch<br/>source, jour]
    C09[C09 Calculer la journée F04<br/>prévu, réalisé arrondi RG13, retard RG12,<br/>absence RG14, heures sup RG15, nuit RG16]
    C10{C10 Écart ? }
    C11[C11 Ouvrir / mettre à jour Anomaly]
    C12[C12 Écrire la Correction RG17<br/>avant, après, motif, auteur]
    C13[C13 Recalculer les jours suivants]
  end
  C01 --> C05
  C02 --> C05
  C03 --> C05
  C05 -- non --> C14[Refus : période clôturée<br/>→ régularisation F17]
  C05 -- oui --> C06
  C06 -- non --> C15[Refus : aucun contrat en vigueur]
  C06 -- oui --> C07
  C07 -- oui --> C16[Pointage ignoré]
  C07 -- non --> C08
  C08 --> C09
  C09 --> C10
  C10 -- oui --> C11
  C10 -- non --> C17[Day computed]
  C11 --> C12
  C12 --> C13 --> C09
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| C01 | Pointer | Employé | F03 | RG11 | P07 | sens | `Punch` | `attendance.punched` |
| C02 | Saisie manuelle | Responsable / RH | F03 | RG10, RG11, RG09 | P02, P06 | employé, heure, sens, motif | `Punch` | `attendance.punched` |
| C03 | Import CSV | RH | F03, F20 | RG09 | P06 | fichier | pointages et rapport | `attendance.punched` |
| C09 | Calculer la journée | Système | F04 | RG07, RG12–RG16, RG13, RG14, RG15, RG16 | P05, P07, P08, P09, P10 | pointages, horaire, férié, absence, suspension | `AttendanceDay` | `attendance.day_computed` |
| C11 | Ouvrir une anomalie | Système | F05 | — | — | écart | `Anomaly` | — |
| C04/C12 | Corriger | Responsable / RH | F05 | RG10, RG17, SoD1 | P02 | anomalie, valeur, motif | `Correction` + recalcul | `attendance.day_computed` |
| C13 | Recalculer | Système | F05 | — | — | dates | journées recalculées | `attendance.day_computed` |

**États** : `Punch` jamais supprimé (annulation tracée) ; `Anomaly` ouvert → clos / classé sans suite.

---

## 4. Soldes et acquisition (SD05, SD06 — F06–F08)

```mermaid
flowchart TD
  subgraph Admin[Administrateur / RH]
    D01[D01 Configurer les types d'absence F06<br/>comportement verrouillé si utilisé RG06]
    D02[D02 Configurer les règles d'acquisition F07]
    D03[D03 Importer les soldes initiaux F20]
  end
  subgraph Sys[Système — tâches planifiées]
    D04[D04 Installation annuelle : ouvrir les soldes<br/>de la période de référence P12]
    D05[D05 Chaque mois : mois validé ? ≥ P11 jours<br/>ou absence compte comme service RG19]
    D06[D06 Calculer l'acquisition RG18<br/>taux × mois + bonus, plafonnée]
    D07[D07 Mouvement ACCRUAL]
    D08[D08 Fin de période : report plafonné P14 RG27<br/>puis expiration P15]
    D09[D09 Alerte N09 : jours expirant sous 30 jours]
  end
  subgraph HR[Gestionnaire RH / Responsable RH]
    D10[D10 Ajuster un solde : motif obligatoire RG28]
    D11{D11 Ajustement &gt; P13 jours ?}
    D12[D12 Approuver par une seconde personne SoD3]
  end
  D04 --> D05 --> D06 --> D07
  D07 --> D08 --> D09
  D01 --> D04
  D02 --> D05
  D03 --> D07
  D10 --> D11
  D11 -- oui --> D12 --> D13[Mouvement ADJUST approuvé]
  D11 -- non --> D13
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| D01 | Gérer les types d'absence | Administrateur | F06 | RG06 | — | code, unité, comportement | `AbsenceType` | — |
| D02 | Gérer les règles d'acquisition | Administrateur | F07 | RG18 | — | type, taux, conditions | `AccrualRule` | — |
| D05–D07 | Acquisition mensuelle | Système | F07, F08 | RG18, RG19, RG30 | P11 | jours travaillés, ancienneté, enfants | `BalanceMovement(ACCRUAL)` | `attendance.balance_changed` |
| D08 | Report et expiration | Système | F08 | RG27 | P14, P15 | solde fin de période | `BalanceMovement(CARRY)` + `(EXPIRY)` | `attendance.balance_changed` |
| D09 | Alerte d'expiration | Système | F08 | — | — | soldes à expirer | notification N09 | `attendance.alert` |
| D10–D12 | Ajustement motivé | RH / Responsable RH | F08 | RG28, SoD3 | P13 | employé, type, jours, motif | `BalanceMovement(ADJUST)` | `attendance.balance_changed` |

---

## 5. Demande d'absence et approbation (SD08 — F09–F13, F18)

```mermaid
flowchart TD
  subgraph Emp[Employé / Demandeur]
    E01[E01 Choisir type, dates, demi-journées ou heures]
    E02[E02 Calculer la durée en jours dus RG23<br/>horaire, fériés, repos]
    E03{E03 Contrôles RG20–RG24 :<br/>chevauchement, solde, prévenance,<br/>plafond, sexe, période clôturée}
    E04[E04 Enregistrer brouillon]
    E05[E05 Joindre le justificatif F12]
    E06[E06 Soumettre : numéro P01]
  end
  subgraph Mgr[Responsable niveau 1 ou délégué F13]
    E07[E07 Approuver / refuser /<br/>demander modification ; motif si refus]
  end
  subgraph HR[Gestionnaire RH niveau 2]
    E08{E08 Niveau 2 requis ?<br/>type.requires_hr_approval ou P19}
    E09[E09 Approuver / refuser]
  end
  subgraph Sys[Système]
    E10[E10 Décompter les jours : solde TAKEN]
    E11[E11 Recalculer les journées de la période d'absence]
    E12[E12 Annulation ou retour anticipé F11<br/>mouvement RETURNED]
    E13[E13 Absence collective F18 : une demande<br/>approuvée par employé]
  end
  E01 --> E02 --> E03
  E03 -- non --> E01
  E03 -- oui --> E04 --> E05 --> E06
  E06 --> E07
  E07 -- refus --> E14[Statut rejetée<br/>N02 à l'employé]
  E07 -- accord --> E08
  E08 -- oui --> E09
  E08 -- non --> E10
  E09 -- refus --> E14
  E09 -- accord --> E10
  E10 --> E11
  E11 --> E15[Approuvée : N02, N04, calendrier 10, paie]
  E13 --> E10
  E15 -.-> E12 --> E10
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| E01–E06 | Créer et soumettre une demande | Employé / RH pour autrui | F09, F12 | RG20–RG24 | P01, P17, P18, P23, P31, P32 | type, dates, motif, pièce | `LeaveRequest` (soumise, numérotée) | `attendance.leave_requested` |
| E07 | Décision niveau 1 | Responsable / délégué | F10, F13 | SoD2 | — | demande | statut `manager_ok` ou `rejected` | `attendance.leave_approved` (si définitif) |
| E09 | Décision niveau 2 | RH | F10 | SoD2 | P19 | demande | statut `approved` ou `rejected` | `attendance.leave_approved` |
| E10–E11 | Décompter et recalculer | Système | F10, F08 | RG22, RG26 | P16 | demande approuvée | `BalanceMovement(TAKEN)`, jours recalculés | `attendance.balance_changed` |
| E12 | Annuler / retour anticipé | Employé + circuit | F11 | — | — | demande approuvée | mouvement `RETURNED` | `attendance.leave_cancelled` |
| E13 | Absence collective | Gestionnaire RH | F18 | RG20, RG22 | — | sélection, type, dates | demandes approuvées + erreurs listées | `attendance.leave_approved` |

**Séparation des tâches** : SoD2 — nul n'approuve sa propre demande ; sans responsable identifié, la demande passe au niveau RH.

---

## 6. Heures supplémentaires et récupération (SD07 — F14, F15)

```mermaid
flowchart TD
  subgraph Sys[Système — calcul du jour]
    G01[G01 Écart positif au-delà de P09 RG15]
    G02[G02 Classer par OvertimeRule :<br/>férié, dimanche, nuit, tranches hebdo]
    G03[G03 Créer OvertimeEntry PROPOSED]
    G04[G04 Plafonds P24 / P29 :<br/>avertissement ou refus]
  end
  subgraph Mgr[Responsable]
    G05[G05 Approuver / rejeter]
    G06{G06 Banque d'heures P20<br/>et choix récupération ?}
  end
  subgraph Sys2[Système]
    G07[G07 Statut APPROVED<br/>transmise à 32 Paie]
    G08[G08 Statut BANKED : compteur récupération<br/>plafond P25, mouvement BANKED]
    G09[G09 Statut REJECTED : non transmise RG29]
  end
  G01 --> G02 --> G03 --> G04 --> G05
  G05 -- refus --> G09
  G05 -- accord --> G06
  G06 -- non --> G07
  G06 -- oui --> G08
  G08 --> G10[Reprise en absence type Récupération]
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| G01–G04 | Classer les heures supplémentaires | Système | F14 | RG15, RG29 | P09, P24, P29 | `AttendanceDay`, règles | `OvertimeEntry(PROPOSED)` | — |
| G05 | Décider | Responsable | F14 | SoD2 | — | entrée proposée | `APPROVED` / `REJECTED` | `attendance.alert` (N08) |
| G06–G08 | Verser en récupération | Système | F15 | — | P20, P25 | entrée approuvée, P20 | `OvertimeEntry(BANKED)`, mouvement `BANKED` | `attendance.balance_changed` |

---

## 7. Feuille de temps, clôture et régularisation (SD09 — F16, F17)

```mermaid
flowchart TD
  subgraph Sys[Système — tâche mensuelle]
    H01[H01 Ouvrir la période du mois]
    H02[H02 Calculer la feuille de temps par employé F16]
    H03[H03 Rappel N11 avant clôture P28<br/>anomalies restantes]
  end
  subgraph Emp[Employé]
    H04[H04 Valider la feuille si P26]
  end
  subgraph Mgr[Responsable]
    H05[H05 Valider la feuille]
    H06{H06 Anomalie ouverte ? RG25}
  end
  subgraph RH[Gestionnaire RH]
    H07[H07 Contrôler : anomalies, feuilles<br/>valider ou forcer avec motif]
    H08[H08 Clôturer la période F17]
    H09[H09 Rouvrir : droit reopen, motif,<br/>paie 32 non validée]
    H10[H10 Enregistrer une Regularization<br/>sur la période ouverte suivante RG26]
  end
  H01 --> H02 --> H03
  H02 --> H04 --> H05 --> H06
  H06 -- oui --> H05
  H06 -- non --> H07
  H07 --> H08
  H08 --> H11[Période CLOSED : verrouillage<br/>événement attendance.period_closed, N12]
  H08 -.-> H09 --> H12[Période OPEN : motif tracé]
  H08 --> H10
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| H01 | Ouvrir la période | Système | F17, F23 | — | P28 | mois | `AttendancePeriod(OPEN)` | — |
| H02 | Générer les feuilles de temps | Système | F16 | RG25 | — | jours, absences, heures sup. | `Timesheet` | — |
| H04–H05 | Valider la feuille | Employé, Responsable | F16 | RG25 | P26 | feuille sans anomalie ouverte | `Timesheet(EMPLOYEE_OK/VALIDATED)` | `attendance.alert` |
| H07–H08 | Clôturer | Gestionnaire RH | F17 | RG26 | — | période, feuilles forcées | `AttendancePeriod(CLOSED)` | `attendance.period_closed` |
| H09 | Rouvrir | Responsable RH | F17 | RG26 | — | motif, paie non validée | période rouverte | — |
| H10 | Régulariser | RH | F17 | RG26 | — | jour clôturé, correction | `Regularization` | `attendance.alert` |

---

## 8. Événements RH, import/export, rapports, libre-service (SD10–SD13 — F19–F24)

```mermaid
flowchart TD
  subgraph HR[Module 31 Dossiers RH — bus d'événements]
    I01[I01 hr.employee_hired]
    I02[I02 hr.contract_suspended / resumed]
    I03[I03 hr.employee_left]
    I04[I04 hr.amendment_applied]
  end
  subgraph Att[33 Présences et congés]
    I05[I05 Affecter l'horaire par défaut, ouvrir le solde]
    I06[I06 Jours non dus pendant la suspension,<br/>acquisition selon compte comme service]
    I07[I07 Arrêter l'acquisition, annuler les demandes futures,<br/>émettre attendance.final_balance]
    I08[I08 Recalculer la durée prévue]
  end
  subgraph Use[Utilisateurs]
    J01[J01 Import CSV / ICS avec simulation F20]
    J02[J02 Export CSV / iCal, flux signé]
    J03[J03 Rapports R01–R10 et tableau de bord F21]
    J04[J04 Calendrier d'équipe F19]
    J05[J05 Libre-service : mon temps F24]
  end
  I01 --> I05
  I02 --> I06
  I03 --> I07
  I04 --> I08
  J01 --> Att
  Att --> J02
  Att --> J03
  Att --> J04
  Att --> J05
```

| Code | Activité | Acteur | F | RG | P | Entrées | Sorties | Événement |
|------|----------|--------|---|----|---|---------|---------|-----------|
| I05 | Embauche | Système (bus) | F22 | RG04 | P04 | `hr.employee_hired` | affectation STD, solde ouvert | — |
| I06 | Suspension / reprise | Système (bus) | F22 | RG30 | — | `hr.contract_suspended/resumed` | jours `suspended`, acquisition | — |
| I07 | Sortie | Système (bus) | F22 | RG30 | — | `hr.employee_left` | acquisition arrêtée, demandes annulées | `attendance.final_balance` |
| I08 | Avenant horaire | Système (bus) | F22 | RG04 | — | `hr.amendment_applied` | journée recalculée | `attendance.day_computed` |
| J01 | Import avec simulation | RH | F20 | — | — | CSV, ICS | rapport d'erreurs + lignes créées | `attendance.punched`, `attendance.holiday_changed` |
| J02 | Export | RH / Employé | F20 | — | — | filtres | CSV, iCal | — |
| J03 | Rapports R01–R10 | RH / Responsable | F21 | — | P30 | période, unité | indicateurs | — |
| J04 | Calendrier d'équipe | Responsable | F19 | RG21 | P27 | unité, mois | absences, conflits | — |
| J05 | Libre-service | Employé | F24 | — | — | utilisateur | mes jours, soldes, demandes | — |

---

## 9. Tâches planifiées (manifeste)

| Tâche | Commande | Cron | Activités |
|-------|----------|------|-----------|
| `daily` | `attendance_daily` | `0 23 * * *` | C09 calcul nocturne, C11 anomalies, G01–G04 heures sup., N05 |
| `periods` | `attendance_periods` | `5 0 1 * *` | H01 ouverture de la période, H02 feuilles du mois précédent |
| `accrual` | `attendance_accrual` | `15 0 2 * *` | D05–D07 acquisition mensuelle, D09 N09 |
| `yearly` | `attendance_yearly` | `30 0 1 1 *` | D08 report/expiration de fin de période, D04 nouvelle période, B01 fériés de l'année |
| `alerts` | `attendance_alerts` | `0 8 * * *` | B07 N10 (1er décembre), N03, N06, N08, N11 |

Chaque commande accepte `--entity` et est idempotente (clés de mouvements et `AlertSent`).
