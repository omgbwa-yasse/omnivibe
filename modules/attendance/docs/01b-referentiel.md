# 33 Présences et congés — Étape 1b : référentiel métier, normes et sous-domaines

Statut : **proposé** (21/12/2026). Précédent : `01-cadrage.md`. Suivant : `02-fonctionnalites.md`.

Convention : ⚠ = valeur ou référence à vérifier sur le texte officiel avant l'étape 3. Aucune valeur légale n'est écrite dans le code : tout passe par le pack pays (`country_packs/cm/attendance.py`) et les paramètres.

Constat sur l'existant : **aucun module d'Omni ne gère les jours fériés** (ni le noyau, ni 10 Calendrier). Ce module en devient le propriétaire ; 10 Calendrier les affiche par événement.

---

## 1. Normes, lois et référentiels

### 1.1 Liste

| Code | Référence | Portée | Usage dans le module |
|------|-----------|--------|----------------------|
| N1 | **Code du travail du Cameroun** (loi n° 92/007 du 14 août 1992) : durée du travail, heures supplémentaires, repos hebdomadaire, congés payés, congé de maternité, permissions exceptionnelles | Pays (pack `cm`) | Durée légale (40 h/semaine hors agriculture ⚠), congé annuel (1,5 jour ouvrable par mois de service effectif ⚠), majorations d'ancienneté et pour les mères ⚠, maternité 14 semaines ⚠, permissions pour événements familiaux (plafond annuel ⚠) |
| N2 | Décret fixant les modalités des heures supplémentaires et leurs majorations ⚠ référence | Pays | Tranches de majoration (jour, nuit, dimanche, jour férié) ⚠ taux |
| N3 | Loi fixant les jours fériés au Cameroun ⚠ référence | Pays | Fériés fixes (1er janvier, 11 février, 1er mai, 20 mai, 15 août, 25 décembre) et mobiles (Vendredi saint, Ascension, Aïd el-Fitr, Aïd el-Kébir, Mouloud ⚠ liste) |
| N4 | Conventions collectives de branche | Pays, branche | Jours de congé supplémentaires, primes de nuit, permissions conventionnelles |
| N5 | **OIT C132** (congés payés), **C014/C106** (repos hebdomadaire), **C001/C030** (durée du travail), **C171** (travail de nuit), **C183** (maternité) | International | Principes : congé minimum, repos de 24 h consécutives, définition du travail de nuit, protection de la maternité |
| N6 | **ISO 8601** (dates, semaines ISO, durées `PT7H30M`) | International | Stockage des durées et des semaines, export |
| N7 | **RFC 5545 iCalendar** | International | Export des absences validées et des jours fériés vers les agendas (10 Calendrier, agendas externes) |
| N8 | **ISO 30414:2018** | International | Indicateur « taux d'absentéisme » (définition et périmètre) |
| N9 | Loi camerounaise sur la protection des données personnelles ⚠ référence | Pays | Motifs médicaux d'absence = donnée sensible ; géolocalisation du pointage (add-on) soumise à information préalable |

### 1.2 Matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion justifiée |
|-------|---------|------------|----------------------------------------|
| N1 | Durée légale hebdomadaire | Oui | Paramètre pack `work.legal_weekly_hours` ; `WorkSchedule.weekly_hours` contrôlé |
| N1 | Repos hebdomadaire | Oui | Contrôle d'horaire : au moins un jour de repos ; anomalie « repos non respecté » |
| N1 | Congé annuel acquis par mois de service | Oui | `AccrualRule` (jours par mois, base « service effectif ») |
| N1 | Majorations d'ancienneté et pour les mères | Oui | `AccrualRule` conditionnelle (ancienneté de `hr`, enfants à charge de `hr.Dependent`) |
| N1 | Périodes assimilées à du travail effectif (maternité, accident du travail…) | Oui | `AbsenceType.counts_as_service` |
| N1 | Permissions exceptionnelles pour événements familiaux | Oui | Types d'absence « mariage, naissance, décès » avec plafond annuel |
| N1 | Congé de maternité | Oui | Type protégé, durée par défaut du pack, lien avec la suspension de `hr` (événement) |
| N1 | Indemnité de congé | **Exclu** | Calcul monétaire = 32 Paie ; ce module fournit les jours pris et les soldes |
| N2 | Majorations des heures supplémentaires | Partiel | Classement des heures en tranches (`OvertimeRule`) ; le **montant** est calculé par 32 Paie |
| N3 | Fériés fixes et mobiles | Oui | `HolidayCalendar`, `Holiday` (date, chômé/payé), fériés mobiles saisis ou importés chaque année |
| N4 | Jours conventionnels | Oui | `AccrualRule` rattachée à une convention (`hr.CollectiveAgreement`) |
| N5 | Travail de nuit | Oui | Plage de nuit paramétrable, heures de nuit classées à part |
| N6 | Durées et semaines ISO | Oui | Durées en minutes en base, affichage et export ISO 8601 |
| N7 | Export iCalendar | Oui | Flux `.ics` des absences approuvées et des fériés |
| N8 | Taux d'absentéisme | Oui | R : heures d'absence / heures prévues, hors congés annuels (définition paramétrable) |
| N9 | Motifs médicaux | Oui | `AbsenceType.confidential` : motif et justificatif masqués hors RH |

---

## 2. Logiciels de référence

| Fonctionnalité |   (Time Off + Attendances) | Kelio / Sage Temps | Factorial / BambooHR | Décision Omni |
|----------------|-------------------------------|--------------------|----------------------|---------------|
| Types d'absence configurables | Oui | Oui | Oui | Retenu (T1) |
| Acquisition automatique (accrual) | Oui, plans d'acquisition | Oui | Oui | Retenu, règles conditionnelles (ancienneté, enfants) |
| Report et expiration des soldes | Oui | Oui | Partiel | Retenu |
| Demi-journées, heures | Oui | Oui | Oui | Retenu (unité jour, demi-jour ou heure par type) |
| Horaires cycliques | Partiel | Oui | Non | Retenu (cycle de n semaines) |
| Badgeuses, biométrie | Kiosque | Oui (cœur) | Non | Add-on `attendance_devices` |
| Géolocalisation | Oui | Oui | Oui | Add-on `attendance_geofence` |
| Anomalies et corrections motivées | Partiel | Oui | Partiel | Retenu (piste d'audit obligatoire) |
| Clôture de période pour la paie | Non (lien direct) | Oui | Non | Retenu : période verrouillée, régularisation sur la suivante |
| Banque d'heures / récupération | Non | Oui | Non | Retenu (compteur « récupération » alimenté par les heures sup. si paramétré) |
| Calendrier d'équipe | Oui | Oui | Oui | Retenu (vue équipe, conflits de dates signalés) |
| Approbation multi-niveaux | Oui | Oui | Oui | 1 niveau + RH dans le module ; plus = add-on `attendance_workflow` |

---

## 3. Glossaire métier

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Horaire de travail | Modèle hebdomadaire ou cyclique de plages prévues | `WorkSchedule`, `ScheduleDay`, `ScheduleSlot` |
| Affectation d'horaire | Horaire applicable à un employé sur une période | `ScheduleAssignment` |
| Calendrier des fériés | Liste des jours fériés d'une entité pour une année | `HolidayCalendar`, `Holiday` |
| Pointage | Événement d'entrée ou de sortie horodaté, avec sa source | `Punch` |
| Journée de présence | Résultat du calcul d'un jour : prévu, réalisé, retard, absence, heures sup. | `AttendanceDay` |
| Anomalie | Écart à traiter (pointage manquant, retard, absence injustifiée, repos non respecté) | `Anomaly` |
| Correction | Modification motivée d'un pointage ou d'une journée | `Correction` |
| Type d'absence | Nature d'absence qui porte son comportement (payée, déduite, justificatif) | `AbsenceType` |
| Règle d'acquisition | Jours acquis par période, selon conditions | `AccrualRule` |
| Solde / compteur | Droits d'un employé pour un type et une période de référence | `LeaveBalance` |
| Mouvement de solde | Acquisition, prise, report, expiration, ajustement (tracé) | `BalanceMovement` |
| Demande d'absence | Demande d'un employé pour un type et des dates | `LeaveRequest` |
| Justificatif | Pièce jointe d'une demande (certificat médical…) | `LeaveAttachment` |
| Heures supplémentaires | Heures au-delà de la durée prévue, classées par tranche | `OvertimeRule`, `OvertimeEntry` |
| Feuille de temps | Récapitulatif mensuel d'un employé, validé | `Timesheet` |
| Période de présence | Mois (par défaut) ouvert, clôturé, rouvert | `AttendancePeriod` |
| Régularisation | Correction portée sur la période suivante après clôture | `Regularization` |

---

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | SD01 horaires, SD02 fériés, SD05 types d'absence et règles d'acquisition, SD07 règles d'heures sup. |
| D02 | Types configurables | `AbsenceType` (unité, payé, déduit, justificatif, confidentiel, genre, plafond), `WorkSchedule` (fixe, cyclique, flexible) |
| D03 | Métadonnées | **Exclue** : les champs variables passent par les types (justificatif, plafond) ; aucun besoin identifié de champs libres |
| D04 | Entrée | Pointage web, saisie manuelle par le responsable, import CSV, add-on badgeuses ; demandes d'absence ; import des soldes initiaux |
| D05 | Vie | Calcul quotidien, anomalies, corrections motivées, approbation, annulation, modification d'une demande |
| D06 | Physique | **Exclue** du MVP : badgeuses dans `attendance_devices` |
| D07 | Numérique | Justificatifs en fichiers protégés (T12) |
| D08 | Mouvements | Mouvements de solde tracés (T4) : acquisition, prise, report, expiration, ajustement |
| D09 | Opérations de masse | Approbation groupée, saisie collective (fermeture de l'entreprise, pont), recalcul d'une période |
| D10 | Sortie | Clôture de période ; à la sortie de l'employé (`hr.employee_left`) : arrêt des acquisitions, solde à payer transmis à 32 |
| D11 | Conformité | Contrôles légaux (durée, repos, plafonds), motifs médicaux confidentiels, piste d'audit des corrections |
| D12 | Organisation | Cloisonnement par entité ; responsable = hiérarchie de `hr` ; délégation d'approbation datée (absence du responsable) |
| D13 | Collaboration | Calendrier d'équipe, commentaires sur les demandes, notifications (5), tâches de justificatif manquant (12 si installé) |
| D14 | Interopérabilité | CSV pointages et soldes, iCalendar, événements vers 32 Paie et 10 Calendrier, API |
| D15 | Publication | Libre-service employé (demander, consulter son solde, pointer) dans le module ; portail externe : non |
| D16 | Recherche et IA | Recherche par employé et période ; pas d'IA au MVP |
| D17 | Pilotage | Absentéisme (ISO 30414), retards, heures sup., soldes et passifs de congés, délai d'approbation |
| D18 | Exploitation | `defaults.py` (types, règles, fériés du pack), calcul nocturne, clôture et acquisition planifiées |

---

## 5. Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions et règles clés | Référentiels / paramètres | Liens |
|----|--------------|--------|--------------------------|---------------------------|-------|
| SD01 | Horaires | `WorkSchedule`, `ScheduleDay`, `ScheduleSlot`, `ScheduleAssignment` | Horaires fixes, cycliques (n semaines), flexibles (plage fixe + volume) ; pauses ; tolérances de retard ; affectation datée par employé ou unité ; horaire par défaut issu du contrat `hr` | Horaires livrés (40 h, 5 j) ; P : tolérance, plage de nuit | `hr` (contrat, `weekly_hours`), 78 (quart publié prioritaire) |
| SD02 | Jours fériés | `HolidayCalendar`, `Holiday` | Fériés fixes générés chaque année, mobiles saisis ou importés ; chômés / payés ; férié travaillé classé à part | Pack pays | 10 Calendrier (affichage), SD04 |
| SD03 | Pointage | `Punch` | Entrée / sortie, source (web, manuel, import, borne), lieu (add-on), dédoublonnage, pointage hors horaire | P : sources autorisées, pointage obligatoire ou non par type d'employé | Add-ons `devices`, `geofence` |
| SD04 | Calcul et anomalies | `AttendanceDay`, `Anomaly`, `Correction` | Calcul quotidien prévu / réalisé ; retard, départ anticipé, absence injustifiée, pointage manquant ; correction motivée et tracée ; recalcul | P : arrondis, seuils | `hr` (statut, suspension) |
| SD05 | Types et droits | `AbsenceType`, `AccrualRule` | Types : payé, non payé, déduit d'un solde, justificatif exigé, délai de prévenance, plafond par événement ou par an, réservé à un sexe, confidentiel, compte comme service effectif ; règles d'acquisition conditionnelles (ancienneté, enfants, convention, type de contrat) | Pack pays | `hr` (ancienneté, enfants, convention) |
| SD06 | Soldes | `LeaveBalance`, `BalanceMovement` | Période de référence (ex. juillet–juin ⚠ ou année civile) ; acquisition mensuelle planifiée ; report plafonné ; expiration ; ajustement motivé ; solde négatif autorisé ou non | P : période de référence, report max, négatif max | 32 (solde à la sortie) |
| SD07 | Heures supplémentaires et récupération | `OvertimeRule`, `OvertimeEntry` | Classement en tranches (jour, nuit, dimanche, férié) ; approbation préalable ou a posteriori ; conversion en récupération si paramétré ; plafonds | Pack (tranches) | 32 (montant) |
| SD08 | Demandes d'absence | `LeaveRequest`, `LeaveAttachment`, `ApprovalDelegation` | Brouillon → soumise → approuvée / refusée → prise → annulée ; calcul de la durée selon l'horaire et les fériés ; chevauchements refusés ; contrôle du solde ; justificatif à fournir sous n jours ; délégation d'approbation | P : délai de prévenance, approbation RH en second niveau | 5, 10, 12, `hr` (hiérarchie) |
| SD09 | Feuilles de temps et périodes | `Timesheet`, `AttendancePeriod`, `Regularization` | Feuille mensuelle validée par l'employé puis le responsable ; clôture de période (verrouillage, événement pour la paie) ; réouverture motivée ; régularisation sur la période suivante | P : période (mois) | 32 (`attendance.period_closed`) |
| SD10 | Opérations collectives | — (services) | Fermeture collective (absence posée pour un groupe), pont, saisie en masse, approbation groupée | — | SD06, SD08 |
| SD11 | Interopérabilité | Importeurs, exportateurs | Import pointages CSV et soldes initiaux (simulation) ; export CSV, iCalendar ; API | — | 10, 32, add-ons |
| SD12 | Pilotage | Indicateurs | Absentéisme, retards, heures sup., passif de congés (jours × salaire journalier transmis par 32 si installé), délai d'approbation, calendrier d'équipe | P : définition de l'absentéisme | 37 Tableaux de bord |
| SD13 | Exploitation | `defaults.py`, commandes | Valeurs par défaut idempotentes ; calcul nocturne ; acquisition mensuelle ; génération des fériés de l'année | — | Registre (3) |

---

## 6. Test de profondeur

| Contrôle | Résultat |
|----------|----------|
| D01–D18 couvertes ou exclues avec raison | ✅ D03 exclue (types suffisent), D06 exclue du MVP (add-on badgeuses) |
| Chaque SD a référentiel ou paramètre, cycle de vie, rapport, import ou export | ✅ (SD10 : services sur les objets de SD06/SD08, justifié) |
| Matrice de conformité sans élément non décidé | ✅ (2 éléments délégués à 32 Paie : montants) |
| Comparaison sans manque non justifié | ✅ |
| Ordre de grandeur | ✅ ~26 classes : WorkSchedule, ScheduleDay, ScheduleSlot, ScheduleAssignment, HolidayCalendar, Holiday, Punch, AttendanceDay, Anomaly, Correction, AbsenceType, AccrualRule, LeaveBalance, BalanceMovement, OvertimeRule, OvertimeEntry, LeaveRequest, LeaveAttachment, ApprovalDelegation, Timesheet, AttendancePeriod, Regularization, AlertSent + listes |

**Test réussi.**

## 7. Points à vérifier avant l'étape 3 (⚠)

1. Code du travail : durée légale (40 h), congé annuel (1,5 jour ouvrable par mois), majorations d'ancienneté et pour les mères, période de référence, maternité (14 semaines), permissions pour événements familiaux et leur plafond.
2. Décret sur les heures supplémentaires : tranches et taux (jour, nuit, dimanche, férié), plafonds.
3. Loi sur les jours fériés : liste exacte, règle quand un férié tombe un dimanche.
4. Référence de la loi sur les données personnelles (motifs médicaux, géolocalisation).

Ces valeurs iront dans `country_packs/cm/attendance.py`, marquées `VERIFY` comme pour `hr`.

## 8. Décisions demandées

1. **Jours fériés dans ce module** (aucun autre module ne les gère) ; 10 Calendrier les affiche par événement.
2. **Montants exclus** : ce module classe les heures et compte les jours ; 32 Paie calcule les montants (heures sup., indemnité de congé).
3. **Approbation à 2 niveaux** dans le module (responsable puis RH, le second désactivable) ; au-delà, add-on `attendance_workflow`.
4. **Récupération (banque d'heures)** incluse au MVP, désactivée par défaut.
