# Groupe 5 — Ressources humaines : cadrage d'ensemble

Statut : **proposé, corrigé** (21/12/2026). Chaque module a son `docs/01-cadrage.md` (même plan : récapitulatif, périmètre, add-ons, décisions, hypothèses, points tranchés).

## 1. Modules et identifiants

| # | Module | App Django | Requiert (modules) | Requiert (add-on / pack) | Profondeur |
|---|--------|------------|--------------------|--------------------------|------------|
| 31 | Dossiers RH | `hr` | — | — | 0 |
| 33 | Présences et congés | `attendance` | `hr` | — | 1 |
| 78 | Planning d'équipes | `shifts` | `hr`, `calendar` | — | 1 |
| 32 | Paie | `payroll` | `hr`, `attendance` | add-on obligatoire « pack paie du pays » (`payroll_<cc>`) | 2 |
| 34 | Recrutement | `recruitment` | `hr` | — | 1 |
| 128 | Santé et sécurité au travail | `ohs` | `hr`, `tasks` | — | 1 |
| 129 | Formation et compétences | `training` | `hr` | — | 1 |

Toutes les profondeurs sont ≤ 3 (noyau non compris).

## 2. Ordre de construction

`hr` → `attendance` → `shifts` → `payroll` + `payroll_cm` → `training` → `recruitment` → `ohs`.
`hr.Employee` est l'objet commun du groupe (et de 80 Notes de frais) ; la paie consomme les présences et le planning ; les trois derniers sont indépendants entre eux.

## 3. Corrections apportées au catalogue (`omni-modules.md`)

1. **32 Paie ne requiert plus 25 Comptabilité.** `modules/accounting` est une coquille vide et la paie fonctionne sans elle (règle des dépendances légères). La passation des écritures devient l'add-on `payroll_accounting_link` (requiert 25 **configuré** : plan comptable, journal de paie), construit comme `treasury_accounting_link`.
2. **Le pack pays de la paie est un add-on obligatoire de 32** (catalogue § 9 : « Paie → pack paie du pays »), pas une extension de `country_packs/cm`. Pour le Cameroun : `addons/payroll_cm`, requiert `payroll` + `pack_cm`. `country_packs/cm` garde les données transverses (devise, jours fériés, SYSCOHADA) ; `payroll_cm` porte les rubriques légales, assiettes, taux et plafonds datés, barème IRPP, déclarations CNPS / DIPE et modèle de bulletin. Les taux seront vérifiés sur les textes en vigueur à l'étape 1b.
3. Ajout d'une section « Add-ons du groupe Ressources humaines » listant les add-ons ci-dessous.

## 4. Add-ons du groupe

| Module | Add-on | Statut | Fonction | Requiert |
|--------|--------|--------|----------|----------|
| 31 | `hr_portal` | Facultatif | Libre-service employé : sa fiche, ses pièces, demandes de mise à jour | `hr` |
| 31 | `hr_documents` | Facultatif | Pièces du dossier stockées et classées dans 14 Archivage | `hr`, 14 Archivage (configuré) |
| 31 | `hr_disciplinary` | Facultatif | Procédures disciplinaires (demande d'explication, sanction, recours) | `hr` |
| 31 | `hr_org_chart` | Facultatif | Organigramme graphique | `hr` |
| 33 | `attendance_devices` | Facultatif | Badgeuses et biométrie, import de fichiers de pointage | `attendance` |
| 33 | `attendance_geofence` | Facultatif | Pointage web géolocalisé dans une zone autorisée | `attendance` |
| 33 | `attendance_workflow` | Conditionnel (dès 3 niveaux d'approbation demandés) | Circuits d'approbation multi-niveaux | `attendance`, 16 Workflows (configuré) |
| 78 | `shifts_auto` | Facultatif | Génération automatique du planning sous contraintes | `shifts` |
| 78 | `shifts_marketplace` | Facultatif | Bourse aux quarts entre employés qualifiés | `shifts` |
| 32 | `payroll_cm` | **Obligatoire** (entité au Cameroun) | Pack paie Cameroun | `payroll`, `pack_cm` |
| 32 | `payroll_accounting_link` | Facultatif | Écritures de paie en comptabilité | `payroll`, 25 Comptabilité (configuré) |
| 32 | `payroll_bank_transfer` | Facultatif | Ordres et fichiers de virement, Mobile Money | `payroll` ; 28 Paiements pour Mobile Money |
| 32 | `payroll_loans` | Facultatif | Prêts et avances sur salaire, échéanciers retenus en paie | `payroll` |
| 32 | `payroll_portal` | Facultatif | Bulletins en ligne pour l'employé | `payroll`, `hr_portal` |
| 34 | `recruitment_careers` | Facultatif | Page carrière publique et formulaire de candidature | `recruitment` |
| 34 | `recruitment_cv_parsing` | Facultatif | Extraction IA du CV, validée par un humain | `recruitment`, 8 Assistant IA |
| 34 | `recruitment_tests` | Facultatif | Tests en ligne | `recruitment` |
| 128 | `ohs_medical` | Facultatif | Visites médicales et aptitudes, accès réservé au médecin | `ohs` |
| 128 | `ohs_lockout` | Facultatif | Consignation / déconsignation (LOTO) liée aux permis | `ohs` |
| 128 | `ohs_chemicals` | Facultatif | Produits dangereux, fiches de données de sécurité | `ohs` |
| 129 | `training_elearning` | Facultatif | Contenus en ligne, SCORM | `training` |
| 129 | `training_reviews` | Facultatif | Entretiens annuels et objectifs | `training` |
| 129 | `training_fund` | Facultatif | Déclarations au fonds national de formation (FNE au Cameroun) | `training`, pack pays |

## 5. Contraintes communes

- **Données sensibles** : salaire, identité, banque, famille, santé, sanctions. Champs masquables par droit, accès journalisé (module 6), durées de conservation et anonymisation (module 125 si installé).
- **Cloisonnement** par entité ; mutation inter-entités tracée ; une entité = un pack paie.
- **Libre-service** web responsive (pas d'application native) par les add-ons portail.
- **Couplage** par événements ou interfaces publiques déclarées uniquement (`hr.Employee` est l'interface publique de `hr`).
- **Valeurs par défaut idempotentes** (`defaults.py`) dans chaque module ; jeux par défaut adaptés par pays via les packs.

## 6. Points tranchés

| Point | Décision par défaut |
|-------|---------------------|
| Grilles conventionnelles (catégorie × échelon → salaire minimum) | Modèle dans `hr`, **valeurs livrées par le pack paie** du pays quand elles existent, modifiables par le client ; datées |
| Permis de travail (128) | Dans le MVP de `ohs` ; seule la consignation LOTO est un add-on |
| Évaluations annuelles | Add-on `training_reviews` (hors MVP) |
| Paie multi-pays dans une entité | Exclu : une entité = un pack paie |
