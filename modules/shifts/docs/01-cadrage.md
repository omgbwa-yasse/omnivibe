# 78 Planning d'équipes — Étape 1 : cadrage

Statut : **proposé, corrigé** (21/12/2026). Pas de code existant. Vue d'ensemble : `docs/groupe-5-rh.md`.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 78 Planning d'équipes, identifiant `shifts` |
| 2 | Type | Transversal (usines, santé, gardiennage, hôtellerie, commerce) |
| 3 | Problème | Plannings sur papier, postes non couverts, remplacements improvisés, heures sup. découvertes à la paie |
| 3 | Objectifs | Taux de couverture des besoins affiché par jour ; 0 planning publié violant une règle bloquante (repos, durée max) ; heures sup. prévues connues avant la clôture de période |
| 4 | Utilisateurs | Planificateur, chef d'équipe, employé (son planning, demande d'échange), gestionnaire RH |
| 5 | Requis | `hr`, `calendar` (quarts publiés dans l'agenda) — profondeur 1. Facultatif : `attendance` (prévu / réalisé), `training` (qualifications) par interface publique |
| 6 | Add-ons | Obligatoires : aucun. Conditionnels : aucun. Facultatifs : `shifts_auto`, `shifts_marketplace` |
| 7 | Contraintes | Pack pays : repos quotidien et hebdomadaire minimal, durée max journalière et hebdomadaire, travail de nuit, repos des jours fériés |
| 8 | Volumes | Jusqu'à 2 000 employés planifiés par entité, horizon de 3 mois ; ~60 000 quarts / mois |

## 2. Périmètre MVP

**Inclus** : modèles de quarts (début, fin, pause, nuit, couleur) ; postes à couvrir et besoins par jour et créneau ; équipes ; cycles de rotation (2×12, 3×8, 5/2…) ; génération d'un planning à partir d'un cycle ; brouillon → publication → verrouillage ; contrôles (repos, durée max, qualification, absence connue) bloquants ou avertissements ; remplacements et échanges avec approbation ; astreintes ; heures sup. prévues ; envoi des quarts publiés vers 10 et 33 par événements ; impression du planning.

**Exclus** : optimisation automatique (`shifts_auto`), bourse aux quarts (`shifts_marketplace`).

## 3. Décisions par défaut

1. Un quart publié modifié produit une notification à l'employé et garde l'historique.
2. Un quart qui chevauche minuit appartient à la journée de son début.
3. La qualification requise n'est contrôlée que si `training` est installé ; sinon le champ est informatif.

## 4. Hypothèses

- H1. Un employé n'a pas deux quarts qui se chevauchent.
- H2. Les besoins sont définis par unité (`org.Unit`) et par poste de travail.
