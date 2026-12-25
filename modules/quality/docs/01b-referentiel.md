# 38 Qualité — Référentiel métier

## Matrice de conformité ISO 9001:2015
| Clause | Exigence | Couverture | Champ / fonction |
|--------|----------|------------|------------------|
| 4.4 | Processus : entrées, sorties, pilote, indicateurs | Oui | `Process` (type, pilote, unité, finalité, entrées / sorties), `QualityObjective.process` |
| 5.3 | Rôles et responsabilités | Oui | `Process.owner`, droits du module |
| 6.1 | Actions face aux risques et opportunités | Partiel | `Action.kind = preventive / improvement` ; registre des risques → module 118 / add-on |
| 6.2 | Objectifs qualité mesurables, planifiés | Oui | `QualityObjective` (cible, sens, fréquence, échéance), `ObjectiveMeasurement` |
| 7.5 | Informations documentées | Exclu | Modules 14 / Documents ; add-on `quality_documents` |
| 8.2.1 / 9.1.2 | Retour client, réclamations, satisfaction | Oui | `NonConformity.source = customer` (réclamation), client, réponse au client |
| 8.7 | Maîtrise des éléments de sortie non conformes | Oui | `NonConformity.correction` (action immédiate), `disposition` (reprise, dérogation, rebut, retour) |
| 9.1 | Surveillance, mesure, analyse | Oui | mesures d'objectifs, indicateurs publiés (module 37), rapports R01–R04 |
| 9.2 | Audit interne | Délégué | Module 118 ; constats → `create_nonconformity(source="audit")` |
| 9.3 | Revue de direction : éléments d'entrée a) à f), éléments de sortie | Oui | `ManagementReview.inputs` (figés à la tenue), `ReviewDecision` → actions |
| 10.2 | Non-conformité et action corrective : réagir, analyser les causes, mettre en œuvre, examiner l'efficacité, conserver les preuves | Oui | cycle de `NonConformity`, `root_cause`, `Action`, vérification d'efficacité, historique (module 6) |
| 10.3 | Amélioration continue | Oui | `Action.kind = improvement`, décisions de revue |

## Logiciels de référence
| Fonction |   Quality | Qualios / BlueKanGo | Décision |
|----------|--------------|---------------------|----------|
| Alertes et points de contrôle production | Oui | — | Écartée (module Production) |
| Fiches de non-conformité avec analyse des causes | Partiel | Oui (5 pourquoi, Ishikawa) | Retenue : méthode choisie, 5 M, cause racine |
| Plan d'actions avec efficacité | Non | Oui | Retenue, avec séparation des tâches |
| Cartographie des processus | Non | Oui | Retenue (liste + pilote, pas de dessin) |
| Revue de direction | Non | Oui | Retenue, éléments d'entrée calculés |
| Gestion documentaire | Non | Oui | Écartée (14 / add-on) |

## Glossaire
| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Processus | Ensemble d'activités qui transforme des entrées en sorties (pilotage, réalisation, support) | `Process` |
| Pilote | Responsable d'un processus | `Process.owner` |
| Objectif qualité | Cible mesurable rattachée à un processus | `QualityObjective` |
| Mesure | Valeur relevée d'un objectif pour une période | `ObjectiveMeasurement` |
| Non-conformité (NC) | Non-satisfaction d'une exigence | `NonConformity` |
| Réclamation | NC dont la source est un client | `NonConformity.source = customer` |
| Correction | Action immédiate pour éliminer la NC constatée | `NonConformity.correction` |
| Traitement du produit | Reprise, dérogation, rebut, retour fournisseur | `NonConformity.disposition` |
| Cause racine | Cause dont l'élimination empêche la réapparition | `NonConformity.root_cause` |
| Action corrective / préventive / d'amélioration | Action sur une cause (constatée / potentielle) ou de progrès | `Action.kind` |
| Efficacité | Constat que l'action a atteint son but | `Action.effective` |
| Revue de direction | Examen périodique du système par la direction | `ManagementReview` |
| Catégorie de NC | Typologie (produit, service, processus, sécurité…) | `NcCategory` |

## Liste de profondeur
| Dim. | Couverture |
|------|-----------|
| D01 Référentiels | Catégories de NC, processus, méthodes d'analyse, 5 M |
| D02 Types | Catégorie (gravité par défaut), type d'action |
| D03 Métadonnées | Exclu au MVP (Omni Studio, module 81) |
| D04 Entrée | Déclaration par tout employé, interface publique pour 118 et les autres modules |
| D05 Vie | Analyse, plan d'actions, vérification, historique |
| D06 Physique | Exclu (le produit non conforme est décrit, pas localisé : Stock / Maintenance) |
| D07 Numérique | Pièces jointes via 14 (add-on documents) — exclu du MVP |
| D08 Mouvements | Exclu |
| D09 Masse | Exclu (volumes modestes) |
| D10 Sortie | Clôture après vérification, annulation motivée, aucune suppression (preuve, §10.2.2) |
| D11 Conformité | ISO 9001, séparation réalisation / vérification, journal |
| D12 Organisation | Cloisonnement par entité, processus rattaché à une unité, visibilité par unité |
| D13 Collaboration | Tâches (12), notifications |
| D14 Interopérabilité | API JSON, interface publique `create_nonconformity` |
| D15 Publication | Exclu (portail client : réclamation via Contacts / portail, plus tard) |
| D16 Recherche | Recherche globale (122) sur numéro et titre |
| D17 Pilotage | Rapports R01–R04, indicateurs publiés pour le module 37 |
| D18 Exploitation | Valeurs par défaut idempotentes, tâche quotidienne de relance |

## Sous-domaines
| SD | Sous-domaine | Objets | Cycle |
|----|--------------|--------|-------|
| SD01 | Processus et objectifs | Process, QualityObjective, ObjectiveMeasurement | créé → mesuré par période → archivé |
| SD02 | Non-conformités | NcCategory, NonConformity | déclarée → analyse → actions → vérification → close / annulée |
| SD03 | Actions | Action | planifiée → en cours → réalisée → vérifiée (efficace / non) ; annulée |
| SD04 | Revue de direction | ManagementReview, ReviewDecision | préparée → tenue (entrées figées, décisions → actions) |

## Test de profondeur
8 classes stockées : le domaine est volontairement recentré, car l'audit (118), les documents (14) et les risques
(118 / add-on) ont leurs propres modules. Chaque sous-domaine a un référentiel ou un paramètre, un cycle complet,
un rapport et une sortie API.
