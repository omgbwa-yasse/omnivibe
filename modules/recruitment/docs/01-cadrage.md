# 34 Recrutement — Étape 1 : cadrage

Statut : **proposé, corrigé** (21/12/2026). Pas de code existant. Vue d'ensemble : `docs/groupe-5-rh.md`.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 34 Recrutement, identifiant `recruitment` |
| 2 | Type | Transversal |
| 3 | Problème | CV perdus dans les boîtes mail, étapes non suivies, évaluations non comparables, candidats sans réponse |
| 3 | Objectifs | Délai moyen de recrutement mesuré ; 100 % des candidats clôturés reçoivent une réponse ; grille d'évaluation commune à chaque offre |
| 4 | Utilisateurs | Chargé de recrutement, manager demandeur, membres du jury, direction (approuve le besoin), candidat externe (via `recruitment_careers`) |
| 5 | Requis | `hr` (la candidature retenue devient un employé) — profondeur 1. Facultatif : 10 Calendrier (entretiens), 129 (compétences requises) par événements |
| 6 | Add-ons | Obligatoires : aucun. Conditionnels : aucun. Facultatifs : `recruitment_careers`, `recruitment_cv_parsing`, `recruitment_tests` |
| 7 | Contraintes | Données des candidats : base légale et consentement, conservation 24 mois par défaut puis anonymisation ; non-discrimination (pas de champ âge, religion, ethnie, situation familiale dans les grilles) |
| 8 | Volumes | 1 à 200 offres ouvertes ; jusqu'à 2 000 candidatures par offre |

## 2. Périmètre MVP

**Inclus** : demande de recrutement et approbation (budget, poste, motif) ; offres (poste, contrat, lieu, date limite, publication interne) ; candidats (fiche unique, dédoublonnage par email / téléphone) et candidatures (CV, lettre, pièces) ; pipeline d'étapes configurable (Kanban) ; entretiens planifiés, jury, grilles d'évaluation pondérées ; vivier ; proposition d'embauche (salaire, date) acceptée ou refusée ; conversion en employé (`hr`) ; refus avec modèle de message ; rapports (entonnoir, délais, sources, taux d'acceptation).

**Exclus** : page carrière publique, tests, extraction IA (add-ons) ; multidiffusion vers les sites d'emploi (plus tard).

## 3. Décisions par défaut

1. Un candidat peut postuler à plusieurs offres : un `Candidate`, plusieurs `Application`.
2. La conversion crée l'employé et un contrat en brouillon dans `hr` via son interface publique ; rien n'est activé sans le gestionnaire RH.
3. Les notes du jury ne sont pas visibles par le candidat ni par les autres membres avant leur propre évaluation (paramétrable).

## 4. Hypothèses

- H1. Recrutement interne et externe partagent le même pipeline ; un candidat interne est lié à son `Employee`.
