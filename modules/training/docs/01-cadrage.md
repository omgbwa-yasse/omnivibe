# 129 Formation et compétences — Étape 1 : cadrage

Statut : **proposé, corrigé** (21/12/2026). Pas de code existant. Vue d'ensemble : `docs/groupe-5-rh.md`.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 129 Formation et compétences, identifiant `training` |
| 2 | Type | Transversal. Fournit les qualifications contrôlées par 78 et 128 (interface publique) |
| 3 | Problème | Formations non tracées, habilitations expirées, aucune vision des compétences disponibles |
| 3 | Objectifs | 0 habilitation expirée sans alerte à J-60 ; plan annuel suivi (prévu / réalisé / budget) ; écart de compétences par poste mesuré |
| 4 | Utilisateurs | Responsable formation, manager (besoins, évaluation), employé (catalogue, inscription), formateur (émargement, évaluation) |
| 5 | Requis | `hr` — profondeur 1. Facultatif : 10 Calendrier (sessions) par événements |
| 6 | Add-ons | Obligatoires : aucun. Conditionnels : aucun. Facultatifs : `training_elearning`, `training_reviews`, `training_fund` |
| 7 | Contraintes | Habilitations réglementaires à durée de validité ; preuves conservées ; déclarations au fonds de formation selon le pays (add-on) |
| 8 | Volumes | 50 à 500 formations au catalogue ; jusqu'à 1 000 sessions et 10 000 inscriptions par an |

## 2. Périmètre MVP

**Inclus** : référentiel de compétences (familles, niveaux) ; profils de compétences par poste ; compétences évaluées par employé avec historique ; catalogue (interne/externe, organisme, durée, coût, compétences visées, validité de l'habilitation) ; recueil des besoins et plan annuel avec budget ; sessions, inscriptions, liste d'attente, convocations, émargement, évaluation à chaud ; attestations et habilitations avec échéance ; plans de développement individuels ; matrice de polyvalence ; rapports.

**Exclus** : e-learning, entretiens annuels, déclarations au fonds (add-ons).

## 3. Décisions par défaut

1. Une session réalisée et émargée met à jour les compétences visées (proposition validée par le manager).
2. Une habilitation expirée émet un événement lu par 78 (bloque l'affectation) et 128.

## 4. Hypothèses

- H1. Les formateurs internes sont des employés ; les externes sont du texte ou une `Party` si 9 est installé.
