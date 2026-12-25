# 33 Présences et congés — Étape 1 : cadrage

Statut : **proposé, corrigé** (21/12/2026). Pas de code existant. Vue d'ensemble : `docs/groupe-5-rh.md`.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 33 Présences et congés, identifiant `attendance` |
| 2 | Type | Transversal. Requis par 32 Paie |
| 3 | Problème | Absences et retards non suivis, soldes de congés calculés à la main, contestations au moment de la paie |
| 3 | Objectifs | Solde de congés exact et consultable par l'employé ; 100 % des périodes clôturées avant le calcul de paie ; délai moyen d'approbation < 48 h mesuré |
| 4 | Utilisateurs | Employé (pointer, demander), responsable hiérarchique (approuver), gestionnaire RH (corriger, clôturer), administrateur du module |
| 5 | Requis | `hr` (profondeur 1). Facultatif par événements : 10 Calendrier (absences affichées), 78 Planning (horaire prévu) |
| 6 | Add-ons | Obligatoires : aucun. Conditionnel : `attendance_workflow` (dès qu'un circuit à 3 niveaux ou plus est demandé). Facultatifs : `attendance_devices`, `attendance_geofence` |
| 7 | Contraintes | Pack pays : congé annuel légal (acquisition mensuelle, majorations ancienneté, mères de famille), congés spéciaux (mariage, naissance, décès), maternité, durée légale hebdomadaire, jours fériés, majorations des heures sup. |
| 8 | Volumes | Jusqu'à 4 pointages par employé et par jour ; 5 000 employés → ~20 000 pointages / jour |

## 2. Périmètre MVP

**Inclus** : horaires de travail (hebdomadaires, cycliques), calendrier des jours fériés par entité ; pointage (web, saisie manuelle, import CSV) ; calcul quotidien (présent, retard, départ anticipé, absence, heures sup.) ; anomalies et corrections motivées et tracées ; types d'absence configurables (payée, non payée, déduite du solde, justificatif exigé) ; règles d'acquisition ; soldes et reports ; demande → approbation → prise → annulation ; feuille de temps mensuelle ; clôture de période (événement `attendance.period_closed` lu par la paie) ; rapports d'absentéisme.

**Exclus** : planning de quarts (78), matériel de pointage (add-on).

## 3. Décisions par défaut

1. Le temps prévu vient de l'horaire du contrat ; si 78 est installé, le quart publié l'emporte.
2. Une période clôturée est verrouillée ; toute correction ultérieure passe par une régularisation reportée sur la période suivante.
3. Le solde ne peut devenir négatif que si un paramètre l'autorise (avec un plafond).

## 4. Hypothèses

- H1. Une période de présence = le mois civil par défaut (paramétrable).
- H2. Les jours fériés viennent du pack pays et sont complétés par l'entité.
