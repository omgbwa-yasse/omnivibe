# 13 Projets — Étape 2 : diagrammes d'activités

Statut : **validé** (29/11/2026). Référence : `docs/01-cadrage.md`.

Légende : `⚡` = événement publié sur le bus après commit ; les appels à 12 Tâches passent par ses services publics (`create_task`, `cancel_task`, `complete_task`).

## 1. Créer et lancer un projet (A01–A04)

```mermaid
flowchart TD
  subgraph PM["Chef de projet / PMO"]
    A01["A01 Créer le projet"] --> D1{"Dates cohérentes ?"}
    D1 -- Non --> A01
    D1 -- Oui --> A02["A02 Définir le budget"]
    A02 --> D2{"Montant valide ?"}
    D2 -- Non --> A02
    D2 -- Oui --> A03["A03 Ajouter les membres"]
    A03 --> A04["A04 Activer le projet"]
  end
  subgraph SYS["Système"]
    A01 --> E1((⚡ project.created))
    A02 --> E2((⚡ project.budget_updated))
    A04 --> E3((⚡ project.activated))
    A04 --> A04b["Journaliser"]
  end
```

Règles : le code `PRJ-AAAA-NNNN` est généré par entité et par année. Le chef de projet est un utilisateur actif de l'entité ; les dates sont cohérentes (fin prévue ≥ début). Le budget est obligatoire, positif ou nul, dans la devise de l'entité par défaut. Un projet peut être activé sans jalon ni tâche, mais le tableau de bord le signale.

## 2. Planifier les jalons et les tâches (A05–A07)

```mermaid
flowchart TD
  subgraph PM["Chef de projet"]
    A05["A05 Créer un jalon"] --> A06["A06 Créer ou lier une tâche"]
    A06 --> D1{"Tâche existante ?"}
    D1 -- Oui --> A06b["Sélectionner la tâche"]
    D1 -- Non --> A06c["Créer la tâche via 12"]
    A06b --> D2{"Même entité ?"}
    D2 -- Non --> A06d["Refuser"]
    D2 -- Oui --> A06e["Rattacher au jalon"]
    A06c --> A06e
    A07["A07 Réorganiser les jalons"] --> A07b["Vérifier l'ordre"]
  end
  subgraph SYS["Système"]
    A06e --> A06f["Enregistrer le lien ProjectTask"]
    A07b --> A07c["Journaliser"]
  end
```

Règles : un jalon a une échéance et un ordre contigu. Une tâche ne peut être liée qu'à un seul projet et doit appartenir à la même entité ; le lien ne modifie jamais la tâche elle-même. La création d'une tâche exige `tasks.add_task` ; le service 12 fixe `source_type = projects.project` et `source_id` = identifiant du projet.

## 3. Suivre l'avancement et le budget (A08–A12)

```mermaid
flowchart TD
  subgraph MEM["Membre / direction"]
    A08["A08 Consulter le tableau de bord"] --> D1{"Droit budget ?"}
    D1 -- Oui --> A08b["Afficher le budget"]
    D1 -- Non --> A08c["Masquer le budget"]
  end
  subgraph PM["Chef de projet / PMO"]
    A09["A09 Saisir une dépense"] --> A09b["Contrôler le droit budget"]
    A11["A11 Mettre le projet en pause"] --> A11b["Saisir le motif"]
    A12["A12 Reprendre le projet"] --> A12b["Vérifier le statut"]
  end
  subgraph SYS["Système"]
    A09b --> D2{"Droit ?"}
    D2 -- Non --> A09c["Refuser (403)"]
    D2 -- Oui --> A09d["Enregistrer la dépense"]
    A09d --> E1((⚡ project.budget_updated))
    A09d --> D3{"Dépenses > budget ?"}
    D3 -- Oui --> A10["A10 Alerter"] --> E2((⚡ project.budget_overrun))
    D3 -- Non --> A09e["Mettre à jour l'avancement"]
    A11b --> E3((⚡ project.on_hold))
    A12b --> E4((⚡ project.resumed))
  end
```

Règles : l'avancement est le pourcentage de tâches terminées (les tâches annulées sont exclues). Le budget et les dépenses exigent `view_budget` / `change_budget`. Un dépassement est signalé, jamais bloquant. La pause exige un motif ; la reprise n'est possible que depuis `on_hold`.

## 4. Clôturer ou annuler un projet (A13–A15)

```mermaid
flowchart TD
  subgraph PM["Chef de projet / PMO"]
    A13["A13 Clôturer le projet"] --> D1{"Tâches ouvertes ?"}
    D1 -- Oui --> A13b["Refuser : terminer ou annuler les tâches"]
    D1 -- Non --> A13c["Confirmer la clôture"]
    A14["A14 Annuler le projet"] --> A14b["Saisir le motif"]
    A14b --> D2{"Motif renseigné ?"}
    D2 -- Non --> A14b
    D2 -- Oui --> A14c["Annuler les tâches ouvertes via 12"]
    A14c --> A14d["Annuler le projet"]
  end
  subgraph SYS["Système"]
    A13c --> E1((⚡ project.closed))
    A14d --> E2((⚡ project.cancelled))
    A15["A15 Refuser une action non autorisée"] --> A15b["Erreur 403"]
  end
```

Règles : la clôture est refusée tant qu'une tâche est ouverte ; elle est définitive (pas de réouverture en MVP). L'annulation exige un motif et annule les tâches ouvertes du projet via le service public de 12. Un projet clôturé ou annulé reste consultable.

## 5. Tableau des activités

| Code | Activité | Acteur | Entrées | Sorties | Règles métier | Événement |
|------|----------|--------|---------|---------|---------------|-----------|
| A01 | Créer le projet | Chef de projet / PMO | Nom, description, dates, unité | Projet en brouillon, code `PRJ-...` | Code unique par entité et année ; dates cohérentes | `project.created` |
| A02 | Définir le budget | Chef de projet / PMO | Montant, devise | Budget du projet | `change_budget` ; devise de l'entité par défaut ; montant ≥ 0 | `project.budget_updated` |
| A03 | Ajouter les membres | Chef de projet | Utilisateurs, rôles | Membres du projet | Un chef ; membres actifs de l'entité | — |
| A04 | Activer le projet | Chef de projet | Projet complet | Projet actif | Journal d'audit ; aucune tâche exigée | `project.activated` |
| A05 | Créer un jalon | Chef de projet | Nom, échéance, ordre | Jalon | Échéance ≥ début ; ordre unique | — |
| A06 | Créer ou lier une tâche | Chef de projet | Tâche ou données de tâche, jalon | Tâche 12 + lien `ProjectTask` | Même entité ; `tasks.add_task` ; une seule liaison | — |
| A07 | Réorganiser les jalons | Chef de projet | Nouvel ordre | Jalons réordonnés | Ordre contigu ; journal | — |
| A08 | Consulter le tableau de bord | Membre / direction | Projet | Avancement, jalons, budget | Avancement = tâches terminées / total ; budget masqué sans droit | — |
| A09 | Saisir une dépense réelle | Chef de projet / PMO | Date, libellé, montant, catégorie | `BudgetEntry` | `change_budget` ; montant > 0 ; même devise | `project.budget_updated` |
| A10 | Alerter sur le dépassement | Système | Budget, dépenses | Alerte | Dépenses > budget ; pas de blocage | `project.budget_overrun` |
| A11 | Mettre le projet en pause | Chef de projet | Projet, motif | Projet `on_hold` | Depuis `active` ; motif obligatoire | `project.on_hold` |
| A12 | Reprendre le projet | Chef de projet | Projet | Projet actif | Depuis `on_hold` uniquement | `project.resumed` |
| A13 | Clôturer le projet | Chef de projet | Projet | Projet `closed` | Aucune tâche ouverte ; immuable ensuite | `project.closed` |
| A14 | Annuler le projet | Chef de projet / PMO | Projet, motif | Projet `cancelled` ; tâches ouvertes annulées | Motif obligatoire ; `tasks.cancel_task` | `project.cancelled` |
| A15 | Refuser une action non autorisée | Système | Utilisateur, action | Erreur 403 | Chef, membre, PMO ou droit explicite | — |

## 6. Points de vigilance

- **A06/A14** : les appels à 12 Tâches sont des appels de service, pas des imports de modèles ; une panne de Tâches ne doit pas laisser un projet dans un état incohérent (transaction et journal).
- **A09/A10** : le budget est informatif ; aucun rapprochement comptable en MVP. Les add-ons feuilles de temps pourront ajouter des dépenses de main-d'œuvre via le même service.
- **A13** : la clôture stricte évite les projets « zombies » ; si l'usage montre le contraire, autoriser la clôture avec tâches annulées.
- **A01** : le code est généré, jamais saisi, pour éviter les doublons.
