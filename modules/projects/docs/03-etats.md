# 13 Projets — Étape 3 : diagrammes d'états

Statut : **validé** (29/11/2026). Référence : `docs/02-activites.md`.

Les états sont des énumérations fermées (`TextChoices`). Chaque transition correspond à une fonction de service et à une permission.

## 1. Projet (`Project`)

```mermaid
stateDiagram-v2
  [*] --> draft: créer
  draft --> active: activer
  draft --> cancelled: annuler
  active --> on_hold: mettre en pause
  on_hold --> active: reprendre
  active --> closed: clôturer
  active --> cancelled: annuler
  on_hold --> cancelled: annuler
  closed --> [*]
  cancelled --> [*]
  note right of closed
    Aucune réouverture en MVP.
  end note
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `draft` | A01 créer | `projects.add_project` | Chef actif ; dates cohérentes | `project.created` |
| `draft` | `active` | A04 activer | `projects.change_project` | Chef actif ; budget renseigné | `project.activated` |
| `draft` | `cancelled` | A14 annuler | `projects.close_project` | Motif obligatoire | `project.cancelled` |
| `active` | `on_hold` | A11 mettre en pause | `projects.change_project` | Motif obligatoire | `project.on_hold` |
| `on_hold` | `active` | A12 reprendre | `projects.change_project` | — | `project.resumed` |
| `active` | `closed` | A13 clôturer | `projects.close_project` | Aucune tâche ouverte | `project.closed` |
| `active` | `cancelled` | A14 annuler | `projects.close_project` | Motif obligatoire ; annule les tâches ouvertes | `project.cancelled` |
| `on_hold` | `cancelled` | A14 annuler | `projects.close_project` | Motif obligatoire ; annule les tâches ouvertes | `project.cancelled` |

### Transitions interdites

- `closed` → tout état : un projet clôturé est définitif en MVP.
- `cancelled` → tout état : un projet annulé ne se rouvre pas.
- `draft` → `closed` : il faut d'abord activer le projet.
- `on_hold` → `closed` : il faut d'abord reprendre le projet.
- `active` → `draft` : pas de retour au brouillon.
- `active` ou `on_hold` → `active` par une simple modification : seule la reprise depuis `on_hold` change l'état.

## 2. Jalon (`Milestone`)

```mermaid
stateDiagram-v2
  [*] --> pending: créer
  pending --> reached: marquer atteint
  pending --> missed: marquer manqué
  missed --> reached: corriger
  reached --> [*]
  note right of missed
    Peut être corrigé en reached si le projet est encore ouvert.
  end note
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `pending` | A05 créer | `projects.change_project` | Échéance ≥ début du projet | — |
| `pending` | `reached` | A06 marquer atteint | `projects.change_project` | Projet `active` ou `on_hold` | `project.milestone_reached` |
| `pending` | `missed` | A07 marquer manqué | `projects.change_project` | Échéance dépassée ; projet ouvert | `project.milestone_missed` |
| `missed` | `reached` | A06 corriger | `projects.change_project` | Projet ouvert | `project.milestone_reached` |

### Transitions interdites

- `reached` → `pending` ou `missed` : un jalon atteint ne redevient pas à venir.
- `missed` → `pending` : on corrige vers `reached`, jamais vers `pending`.
- Toute transition sur un projet `closed` ou `cancelled`.
- Un jalon ne peut pas être marqué `reached` avant sa création ou sur un projet en brouillon.

## 3. Règles transverses

- **Budget** : les lignes de dépense (`BudgetEntry`) n'ont pas de cycle de vie ; elles sont créées et restent immuables. Une correction se fait par une nouvelle ligne d'ajustement, jamais par modification silencieuse.
- **Membres** : l'ajout ou le retrait d'un membre ne change pas l'état du projet ; il est journalisé.
- **Tâches** : le statut des tâches est indépendant ; l'avancement est recalculé à la lecture. Une tâche annulée ne rouvre pas un projet clôturé.
- **Clôture** : la condition « aucune tâche ouverte » est vérifiée dans la transaction de clôture, pas seulement dans l'interface.
