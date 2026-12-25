# 32 Paie — Étape 1 : cadrage

Statut : **proposé, corrigé** (21/12/2026). Pas de code existant. Vue d'ensemble : `docs/groupe-5-rh.md`.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 32 Paie, identifiant `payroll` |
| 2 | Type | Transversal |
| 3 | Problème | Paie sur tableur, erreurs de cotisations, déclarations sociales et fiscales en retard, aucun historique fiable |
| 3 | Objectifs | Bulletins recalculables et justifiés ligne à ligne ; déclarations sociales et fiscales produites sans ressaisie ; clôture mensuelle en moins d'un jour |
| 4 | Utilisateurs | Gestionnaire de paie (calcule), responsable paie (valide, clôture), DAF (lecture, virements), employé (ses bulletins via `payroll_portal`) |
| 5 | Requis | `hr`, `attendance` (profondeur 2). **25 Comptabilité n'est plus requis** : liaison par l'add-on `payroll_accounting_link` |
| 6 | Add-ons | **Obligatoire** : pack paie du pays de l'entité (`payroll_cm` pour le Cameroun ; sans pack, la paie ne calcule pas). Facultatifs : `payroll_accounting_link`, `payroll_bank_transfer`, `payroll_loans`, `payroll_portal` |
| 7 | Contraintes | Rubriques légales, assiettes, taux et plafonds **datés** fournis par le pack ; bulletin à valeur probante (non modifiable après clôture, numérotation sans trou) ; conservation légale des livres de paie ; salaires = données sensibles |
| 8 | Volumes | 5 à 5 000 bulletins par mois et par entité ; 1 000 bulletins calculés en moins de 2 minutes (Celery) |

## 2. Périmètre MVP

**Inclus** : rubriques (gains, retenues, cotisations salariales et patronales, bases, informations) avec formules déclaratives ; profils de paie (rubriques par catégorie d'employés) ; éléments fixes (du contrat) et variables (primes, heures sup. de 33/78, absences) ; périodes de paie ; calcul, simulation, contrôles bloquants, validation, clôture ; rappels et régularisations ; bulletins PDF ; livre de paie ; états de cotisations et déclarations définis par le pack ; solde de tout compte (déclenché par la sortie dans `hr`) ; journal de paie exportable (CSV, Excel).

**Exclus** : comptabilisation, virements, prêts, portail (add-ons) ; paie multi-pays dans une même entité.

## 3. Décisions par défaut

1. Moteur de calcul **générique** : variables, formules, ordre de calcul, arrondis, barèmes par tranches. **Aucune règle nationale dans le code de `payroll`**.
2. Le pack paie livre des rubriques système (non supprimables, modifiables seulement par une nouvelle version datée) ; le client ajoute ses rubriques propres.
3. Un bulletin clos ne se modifie jamais : on corrige par un rappel sur une période ultérieure.
4. Calcul de la paie toujours sur une période de présence clôturée (sauf simulation).

## 4. Hypothèses

- H1. Une période de paie = le mois civil, alignée sur la période de présence.
- H2. Une entité = une devise de paie = un pack paie.
- H3. Taux et barèmes du pack Cameroun (CNPS, IRPP, CAC, CFC, FNE, RAV, TDL, SMIG) vérifiés sur les textes en vigueur à l'étape 1b, livrés avec leur date d'effet et leur source.
