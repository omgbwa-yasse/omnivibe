# 118 Audit interne — Référentiel métier

## Normes et matrice de conformité
| Norme | Élément | Couverture | Champ, fonction ou exclusion |
|-------|---------|-----------|------------------------------|
| IIA GIAS 2024, domaine II (éthique) | Objectivité, indépendance | Oui | RG02 : un auditeur ne peut pas auditer sa propre unité (P02) ; l'audité ne peut pas faire partie de l'équipe |
| IIA GIAS 9.4 | Plan d'audit fondé sur les risques | Oui | `AuditableArea.risk`, `cycle_months`, `AuditPlan`, R04 couverture |
| IIA GIAS 9.4 | Approbation du plan | Oui | `AuditPlan.status = approved`, `approved_by`, `approved_at` |
| IIA GIAS 13.1–13.6 | Planification de la mission : objectifs, périmètre, critères, programme | Oui | `Audit.objectives`, `scope`, `criteria`, `ChecklistItem` |
| IIA GIAS 14.1–14.6 | Travail de terrain, documentation | Oui | `ChecklistItem.result`, `notes`, `tested_by`, `tested_at` ; documents de travail réservés à l'équipe |
| IIA GIAS 14.3–14.4 | Constats : condition, critère, cause, effet, recommandation | Oui | `Finding.condition`, `criteria`, `cause`, `effect`, `recommendation` |
| IIA GIAS 14.5 | Gravité des constats | Oui | `Finding.severity` |
| IIA GIAS 15.1 | Communication des résultats, conclusion | Oui | `Audit.opinion`, `conclusion`, rapport provisoire puis définitif |
| IIA GIAS 15.2 | Plan d'action de la direction | Oui | `Finding.response`, `AuditAction` |
| IIA GIAS 15.2 | Suivi de la mise en œuvre | Oui | `AuditAction.status` jusqu'à `verified`, rappels, R03 |
| IIA GIAS 11.5 | Acceptation du risque par la direction | Oui | `Finding.agreed = false` avec motif, journal ; visible dans le rapport |
| ISO 19011 §6.2–6.6 | Programme, lancement, préparation, réalisation, rapport, suivi | Oui | États de `Audit` (docs/05-etats.md) |
| ISO 19011 §5.5.7 | Enregistrements du programme | Oui | Journal `AuditNote` et journal du noyau |
| ISO 9001 §9.2 | Audit interne du SMQ et non-conformités | Oui | Type « Qualité ISO 9001 » ; `raise_nonconformity` vers le module 38 |
| COSO 2013 | Composantes du contrôle interne | Partiel | `AuditType.standard` et rubrique de chaque point de contrôle ; la cartographie complète relève de l'add-on `audit_risk_register` |

## Logiciels de référence
| Fonction | TeamMate+ | AuditBoard | Décision |
|----------|-----------|-----------|----------|
| Univers d'audit et plan fondé sur les risques | Oui | Oui | Retenu, simplifié : 4 niveaux de risque et un cycle |
| Programme de travail type | Oui | Oui | Retenu : modèle porté par le type d'audit, copié au lancement |
| Constats en 5 C (condition, critère, cause, effet, correction) | Oui | Oui | Retenu |
| Réponses de la direction et suivi des actions | Oui | Oui | Retenu, avec vérification par l'auditeur (P06) |
| Feuilles de temps | Oui | Oui | Add-on `audit_time` |
| Lien vers les non-conformités Qualité | Non natif | Non natif | Amélioré : interface publique du module 38 |

## Glossaire
| Terme | Définition | Nom technique |
|-------|-----------|---------------|
| Type d'audit | Nature de la mission (conformité, financier, opérationnel, informatique, qualité) ; porte le préfixe et le programme type | `AuditType` |
| Univers d'audit | Ensemble des domaines auditables de l'entité | `AuditableArea` |
| Plan d'audit | Missions retenues pour une année, approuvées | `AuditPlan` |
| Mission | Un audit, de son lancement à sa clôture | `Audit` |
| Responsable de mission | Auditeur qui conduit la mission | `Audit.lead` |
| Audité | Responsable du processus ou du domaine audité | `Audit.auditee` |
| Programme de travail | Liste des contrôles à réaliser | `ChecklistItem` |
| Constat | Écart ou observation relevé par l'audit | `Finding` |
| Réponse de la direction | Accord, ou acceptation motivée du risque | `Finding.response`, `agreed` |
| Plan d'action | Action corrective engagée par l'audité | `AuditAction` |
| Opinion | Conclusion globale : satisfaisant, à améliorer, insatisfaisant | `Audit.opinion` |

## Liste de profondeur
| Dimension | Couverture |
|-----------|-----------|
| D01 Référentiels | Types d'audit, univers d'audit |
| D02 Types configurables | `AuditType` : préfixe, norme, programme type |
| D03 Métadonnées | Exclu : les champs du constat sont normés (IIA) |
| D04 Entrée | Plan, mission hors plan |
| D05 Vie | Terrain, constats, rapport provisoire, réponses, rapport définitif |
| D06 Physique | Exclu (pas d'objet physique) |
| D07 Numérique | Add-on `audit_documents` |
| D08 Mouvements | Exclu |
| D09 Opérations de masse | Exclu : les volumes sont faibles |
| D10 Sortie | Clôture après vérification, annulation motivée |
| D11 Conformité | Indépendance, confidentialité des documents de travail, journal |
| D12 Organisation | Unité auditée, cloisonnement par entité et par unité |
| D13 Collaboration | Équipe, journal, réponses de l'audité |
| D14 Interopérabilité | Événements, interface vers Qualité, API |
| D15 Publication | Exclu (pas de portail) |
| D16 Recherche | Recherche globale par numéro et titre |
| D17 Pilotage | R01–R04, 6 indicateurs |
| D18 Exploitation | Valeurs par défaut idempotentes, commande quotidienne |

## Sous-domaines
| SD | Objet | Fonctions |
|----|-------|-----------|
| SD01 Référentiels | `AuditType`, `AuditableArea` | F01 |
| SD02 Planification | `AuditPlan`, couverture de l'univers | F02, R01, R04 |
| SD03 Mission | `Audit`, équipe, journal | F03–F05, F09, F10 |
| SD04 Travail de terrain | `ChecklistItem` | F06 |
| SD05 Constats et rapport | `Finding`, opinion | F07, F08 |
| SD06 Suivi | `AuditAction`, rappels | F11, F12, R03 |
| SD07 Intégrations | Qualité, notifications, tableaux de bord | F13 |

**Test de profondeur** : chaque dimension est couverte ou exclue avec une raison. Chaque sous-domaine a un référentiel ou un paramètre, un cycle de vie complet et un rapport.

Le module compte 9 classes. C'est volontaire : les risques détaillés, les pièces et les temps passés relèvent d'add-ons, et les non-conformités du module Qualité.
