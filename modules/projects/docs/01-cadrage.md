# 13 Projets — Étape 1 : cadrage

Statut : **validé** (29/11/2026). Aucun code existant : le module n'existe pas encore.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 13 Projets, identifiant `projects` |
| 2 | Type | Module transversal (Collaboration). Requis par aucun autre module du catalogue à ce jour, mais il s'appuie sur 12 Tâches |
| 3 | Problème résolu | Les projets sont suivis dans des tableurs : jalons oubliés, tâches dispersées, budget consommé sans visibilité, aucune trace des décisions |
| 3 | Utilisateurs | Chef de projet, membres de l'équipe projet, direction / PMO, maître d'ouvrage |
| 4 | Modules requis | 12 Tâches (profondeur 1) |
| 5 | Add-ons | Facultatifs (catalogue § 15) : Gantt, feuilles de temps terrain, portail client. Les feuilles de temps deviennent **obligatoires** quand le projet est facturé au temps passé (conditionnel) |
| 6 | Contraintes | Budget en devise de l'entité ; pas d'intégration comptable en MVP (27 Trésorerie et 28 Paiements plus tard) ; données personnelles limitées (membres, temps passé dans l'add-on) |
| 7 | Périmètre MVP | Voir § 2 |

## 2. Périmètre MVP

**Inclus** :

- **projet** : code unique par entité, nom, description, chef de projet, unité porteuse, statut, dates de début et de fin prévue, budget (montant et devise) ;
- **membres** : utilisateurs avec rôle (chef de projet, membre, observateur) ;
- **jalons** : nom, échéance, état (à venir / atteint / manqué), ordre ;
- **tâches** : créer ou lier des tâches du module 12, les rattacher à un jalon ; le statut des tâches alimente l'avancement ;
- **budget** : lignes de dépense réelles (date, libellé, montant, catégorie) saisies par le chef de projet ; total dépensé, écart avec le budget ; aucune écriture comptable ;
- **tableau de bord** : avancement, jalons en retard, budget consommé, tâches ouvertes ;
- **clôture** : refusée s'il reste des tâches ouvertes ; l'annulation annule les tâches ouvertes avec un motif ;
- historique des créations, modifications, changements de statut et de budget (journal d'audit).

**Add-on livré avec** : aucun. Les add-ons du catalogue restent facultatifs et seront développés après le module, sur demande.

**Exclus** : Gantt, feuilles de temps, portail client, facturation au temps passé, dépendances entre tâches (le module 12 n'en a pas), gestion de capacité et de ressources, pièces jointes (module 14).

## 3. Décisions prises par défaut (à corriger si besoin)

1. **Droits** : `projects.view_project` (tous les agents de l'entité), `projects.add_project`, `projects.change_project` (chef de projet ou PMO), `projects.manage_members`, `projects.close_project`, `projects.view_budget`, `projects.change_budget`. Le budget est séparé du reste : la direction / le PMO le voit et le modifie, les membres ne le voient pas par défaut.
2. **Visibilité** : tous les agents de l'entité voient la liste, l'avancement et les jalons ; le budget et les lignes de dépense exigent `view_budget` ; les détails des tâches restent soumis aux droits de 12 Tâches.
3. **Avancement** : pourcentage de tâches terminées (les tâches annulées sont exclues). Un projet sans tâche affiche 0 % et le tableau de bord le signale.
4. **Budget** : `budget_amount` (montant prévu) et `BudgetEntry` (dépenses réelles). Pas d'engagements ni de prévisions en MVP. Devise par défaut = devise de l'entité ; pas de conversion.
5. **Statuts** : `draft` → `active` → `on_hold` ↔ `active` → `closed` ; `cancelled` depuis `draft`, `active` ou `on_hold`. Un projet clôturé est immuable (pas de réouverture en MVP).
6. **Code** : généré par entité et par année (`PRJ-2026-0001`), stable, non modifiable.
7. **Tâches** : table de lien `ProjectTask` (projet, tâche, jalon facultatif). Une tâche ne peut être liée qu'à un projet de la même entité ; supprimer le lien ne supprime jamais la tâche.
8. **Jalon atteint** : marqué manuellement par le chef de projet ; l'atteinte n'est pas déduite automatiquement des tâches en MVP.
9. **Pas de suppression** : un projet est annulé ou clôturé, jamais effacé.
10. **Clé UUID** (`OmniModel`).

## 4. Hypothèses

- H1. Un projet a un seul chef de projet, utilisateur actif de l'entité.
- H2. Un projet peut ne pas avoir d'unité porteuse ; il reste rattaché à l'entité.
- H3. Une tâche ne peut être liée qu'à un seul projet.
- H4. Le budget est informatif : la comptabilité générale reste dans 21/27 ; aucun rapprochement automatique en MVP.
- H5. Les membres du projet doivent avoir le droit `tasks.add_task` pour créer des tâches ; sinon le service refuse la création.

## 5. Points ouverts

1. **Gantt** : add-on à développer dans ce lot ou plus tard ? (le MVP n'en dépend pas).
2. **Feuilles de temps** : add-on conditionnel ; faut-il une validation des temps par le chef de projet, et un coût horaire par membre ?
3. **Portail client** : nécessite 9 Contacts ; à cadrer comme add-on.
4. **Dépendances entre tâches** : le module 12 ne les gère pas ; faut-il les ajouter à Tâches (impact transverse) ou les garder dans un add-on Projets ?
5. **Budget** : le suivi prévu/réel suffit-il, ou faut-il des engagements et des prévisions par exercice ?
