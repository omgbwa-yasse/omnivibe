# 128 Santé et sécurité au travail — Étape 1 : cadrage

Statut : **validé** (22/12/2026). Pas de code existant. Vue d'ensemble : `docs/groupe-5-rh.md`.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 128 Santé et sécurité au travail, identifiant `ohs` |
| 2 | Type | Transversal |
| 3 | Problème | Accidents déclarés hors délai à l'organisme de sécurité sociale, EPI remis sans traçabilité, risques non évalués, actions correctives oubliées |
| 3 | Objectifs | 100 % des accidents déclarés dans le délai légal ; taux de fréquence et de gravité calculés chaque mois ; 100 % des actions correctives suivies jusqu'à clôture |
| 4 | Utilisateurs | Tout employé (déclarer incident ou presque-accident), responsable HSE, chef de site, comité d'hygiène et sécurité, médecin du travail (via `ohs_medical`), direction |
| 5 | Requis | `hr`, `tasks` (actions correctives) — profondeur 1. Facultatif : 35 Maintenance, 38 Qualité par événements |
| 6 | Add-ons | Obligatoires : aucun. Conditionnels : aucun. Facultatifs : `ohs_medical`, `ohs_lockout`, `ohs_chemicals` |
| 7 | Contraintes | ISO 45001 ; pack pays : délai et formulaire de déclaration d'accident du travail, comité d'hygiène et sécurité, registre des accidents ; données médicales très sensibles |
| 8 | Volumes | 1 à 50 sites ; jusqu'à 500 incidents, 5 000 dotations d'EPI et 200 inspections par an et par entité |

## 2. Périmètre MVP

**Inclus** : sites et zones ; registre des dangers et évaluation des risques (gravité × probabilité, document unique, réévaluation périodique) ; incidents, presque-accidents et accidents (victimes, témoins, lésions, arrêt de travail, enquête, arbre des causes) ; déclaration réglementaire selon le pack ; actions correctives et préventives créées comme tâches (12) ; EPI (catalogue, tailles, dotation, renouvellement, restitution) ; inspections et audits avec check-lists ; **permis de travail** (types, validité, autorisations, clôture) ; indicateurs TF, TG, jours sans accident.

**Exclus** : consignation LOTO, suivi médical, produits chimiques (add-ons).

## 3. Décisions par défaut

1. Toute personne connectée peut déclarer un incident ; le reste est réservé au rôle HSE.
2. Les informations médicales de l'accident (lésions, arrêt) sont des champs sensibles.
3. Un incident ne se supprime jamais ; il se classe sans suite avec motif.

## 4. Hypothèses

- H1. Un site HSE est rattaché à une unité (`org.Unit`) ; pas de dépendance au module Maintenance.

## 5. Décision ajoutée à la validation (22/12/2026)

4. Les intervenants d'un permis de travail doivent détenir les habilitations exigées par son type, lues dans le module 129 Formation (`training.interface.has_qualification`), si ce module est actif et si P11 est vrai.
