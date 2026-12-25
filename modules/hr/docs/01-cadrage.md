# 31 Dossiers RH — Étape 1 : cadrage

Statut : **proposé, corrigé** (21/12/2026). Pas de code existant. Vue d'ensemble : `docs/groupe-5-rh.md`.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 31 Dossiers RH, identifiant `hr` |
| 2 | Type | Transversal, socle du groupe 5. Fournit l'objet commun `hr.Employee` (requis par 32, 33, 34, 78, 80, 128, 129) |
| 3 | Problème | Dossiers du personnel dispersés (papier, Excel), contrats échus non détectés, pièces manquantes, effectif réel inconnu |
| 3 | Objectifs | 100 % des employés actifs avec dossier complet ; 0 fin de CDD ou de période d'essai sans alerte à J-30 ; registre du personnel éditable à tout moment |
| 4 | Utilisateurs | Gestionnaire RH, responsable RH, responsable hiérarchique (son équipe), employé (via `hr_portal`), direction (lecture, tableaux de bord) |
| 5 | Requis | Aucun hors noyau (profondeur 0). Requis configuré : aucun |
| 6 | Add-ons | Obligatoires : aucun. Conditionnels : aucun. Facultatifs : `hr_portal`, `hr_documents`, `hr_disciplinary`, `hr_org_chart` |
| 7 | Contraintes | Code du travail via pack pays : types de contrats, durée max et renouvellements des CDD, durée de la période d'essai par catégorie, registre de l'employeur, n° d'immatriculation sociale, certificat de travail obligatoire à la sortie ; données personnelles sensibles |
| 8 | Volumes | 5 à 5 000 employés par entité ; 20 à 50 pièces par dossier |

## 2. Périmètre MVP

**Inclus** : fiche employé (état civil, coordonnées, identité, famille et ayants droit, personnes à prévenir, coordonnées bancaires) ; matricule configurable ; emplois et rattachement à `org.Position` / `org.Unit` ; catégorie et échelon (grilles conventionnelles datées) ; contrats et avenants (type, dates, période d'essai, temps de travail, salaire de base) ; cycle de vie (candidat embauché → en essai → confirmé → suspendu → sorti) ; mouvements (mutation, promotion, changement de poste, détachement, inter-entités) ; sortie (motif, préavis, solde demandé à la paie, certificat de travail) ; pièces exigées par type de contrat, avec date d'expiration ; registre du personnel ; alertes d'échéance ; import Excel avec simulation ; export.

**Exclus** : paie (32), temps (33), évaluations (`training_reviews`), organigramme graphique (`hr_org_chart`).

## 3. Décisions par défaut

1. `Employee` est autonome ; lien facultatif vers `contacts.Party` (9 n'est pas requis).
2. Lien facultatif `Employee.user` ; obligatoire seulement pour le libre-service.
3. Un employé qui a eu un contrat ne se supprime jamais : sortie puis archivage (patron T6).
4. Salaire, identité, banque, famille, santé = champs sensibles (droit `hr.view_sensitive`).
5. Grilles conventionnelles : modèle dans `hr`, valeurs livrées par le pack paie du pays, modifiables, datées.
6. Clé UUID (`OmniModel`), comme les autres modules.

## 4. Hypothèses

- H1. Un employé n'a qu'un contrat **en vigueur** à une date donnée dans une entité.
- H2. Le matricule est unique par organisation et ne change pas lors d'une mutation.
- H3. Une réembauche reprend le même dossier (nouveau contrat), l'ancienneté est paramétrable (reprise ou non).
