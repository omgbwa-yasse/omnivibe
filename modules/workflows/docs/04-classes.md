# 16 Workflows — Étape 4 : diagramme de classes et dictionnaire de données

Statut : **validé** (29/11/2026). Références : `01-cadrage.md`, `02-activites.md`, `03-etats.md`.

> **v0.2 (23/12/2026)** : ce document décrit la v0.1. L'état exact des objets de la v0.2 (17 classes, dont catégories, calendriers, délégations, liens externes, déclencheurs) est généré depuis le code dans `06-classes.md`, et les règles sont dans `02-fonctionnalites-v02.md`.

Objets communs réutilisés, jamais recréés : `org.Entity`, `org.Unit`, utilisateur Django (`auth.User`), `tasks.Task` (module 12, rappel d'étape). Aucun contact externe : le demandeur et les approbateurs sont des comptes internes.

```mermaid
classDiagram
  class Entity
  class Unit
  class User
  class Task
  class WorkflowDefinition {
    +UUID id
    +str code
    +str name
    +str description
    +int version
    +Status status
    +dict form_schema
    +datetime published_at
    +datetime retired_at
  }
  class WorkflowStep {
    +int order
    +str name
    +ApproverType approver_type
  }
  class WorkflowInstance {
    +UUID id
    +str reference
    +str subject
    +dict data
    +Status status
    +datetime submitted_at
    +datetime decided_at
    +str cancel_reason
    +datetime cancelled_at
  }
  class WorkflowStepInstance {
    +int order
    +Status status
    +datetime decided_at
    +str comment
  }
  Entity "1" --> "*" WorkflowDefinition
  WorkflowDefinition "1" --> "*" WorkflowStep
  User "0..1" --> "*" WorkflowStep : approver_user
  Unit "0..1" --> "*" WorkflowStep : approver_unit
  Entity "1" --> "*" WorkflowInstance
  WorkflowDefinition "1" --> "*" WorkflowInstance : pinned_version
  User "1" --> "*" WorkflowInstance : requester
  WorkflowInstance "1" --> "*" WorkflowStepInstance
  WorkflowStep "1" --> "*" WorkflowStepInstance
  WorkflowInstance "0..1" --> "1" WorkflowStepInstance : current_step
  Task "0..1" --> "1" WorkflowStepInstance : reminder
  User "0..1" --> "*" WorkflowStepInstance : decided_by
  Unit "0..1" --> "*" WorkflowStepInstance : assignee_unit
```

## Dictionnaire de données

| Classe | Champ | Type | Obligatoire | Défaut | Contraintes | Sensible | Modifiable selon l'état | Description |
|--------|-------|------|-------------|--------|-------------|----------|-------------------------|-------------|
| WorkflowDefinition | id | UUID | Oui | auto | PK | Non | — | `OmniModel` |
| WorkflowDefinition | entity | FK Entity | Oui | — | cloisonnement | Non | Non | |
| WorkflowDefinition | code | texte 50 | Oui | — | unique (entity, code, version) ; immuable | Non | Non | |
| WorkflowDefinition | name, description | texte 200, 5 000 | Oui / Non | | | Non | Oui en `draft` | |
| WorkflowDefinition | version | entier | Oui | 1 | `>= 1` ; croissante par code | Non | Non | Version publiée immuable |
| WorkflowDefinition | status | `draft` / `published` / `retired` | Oui | `draft` | transitions `03-etats.md` | Non | Par les services | |
| WorkflowDefinition | form_schema | JSON | Oui | `[]` | validé à la publication ; types fermés | **Oui** (champs marqués) | Non après publication | Voir ci-dessous |
| WorkflowDefinition | published_at, retired_at | datetime | Selon statut | | | Non | Non | |
| WorkflowStep | definition | FK WorkflowDefinition | Oui | | cascade | Non | Non | |
| WorkflowStep | order | entier | Oui | 1 | unique (definition, order) ; contigu à partir de 1 | Non | Oui en `draft` | Séquentiel (H2) |
| WorkflowStep | name | texte 120 | Oui | — | non vide | Non | Oui en `draft` | |
| WorkflowStep | approver_type | `user` / `unit` | Oui | `user` | | Non | Oui en `draft` | |
| WorkflowStep | approver_user | FK User | Si `user` | | compte actif de l'entité | Non | Oui en `draft` | Un seul approbateur (H1) |
| WorkflowStep | approver_unit | FK Unit | Si `unit` | | unité de la même entité | Non | Oui en `draft` | Décision nominative |
| WorkflowInstance | id | UUID | Oui | auto | PK | Non | — | |
| WorkflowInstance | entity | FK Entity | Oui | — | entité du demandeur (H3) | Non | Non | |
| WorkflowInstance | reference | texte 20 | Oui | séquence `WF-{YYYY}-{SEQ:5}` | unique (entity, reference) ; immuable | Non | Non | |
| WorkflowInstance | definition | FK WorkflowDefinition | Oui | | même entité ; version figée | Non | Non | H4 |
| WorkflowInstance | subject | texte 200 | Oui | — | non vide | **Oui** | Non après soumission | |
| WorkflowInstance | data | JSON | Oui | `{}` | conforme à `form_schema` | **Oui** (champs sensibles) | Non après soumission | Valeurs figées |
| WorkflowInstance | status | `submitted` / `in_progress` / `approved` / `rejected` / `cancelled` | Oui | `submitted` | transitions `03-etats.md` | Non | Par les services | |
| WorkflowInstance | requester | FK User | Oui | auteur | compte actif | Non | Non | Séparation des tâches |
| WorkflowInstance | current_step | FK WorkflowStepInstance | Non | première étape | doit appartenir à l'instance | Non | Par les services | Étape en attente |
| WorkflowInstance | submitted_at, decided_at | datetime | Oui / Non | auto | | Non | Non | |
| WorkflowInstance | cancel_reason, cancelled_at | texte 500, datetime | À l'annulation | | motif obligatoire | Non | Non | |
| WorkflowStepInstance | instance | FK WorkflowInstance | Oui | | cascade | Non | Non | |
| WorkflowStepInstance | step | FK WorkflowStep | Oui | | unique (instance, step) | Non | Non | |
| WorkflowStepInstance | order | entier | Oui | ordre de l'étape | | Non | Non | Recopié pour trier |
| WorkflowStepInstance | status | `pending` / `approved` / `rejected` / `cancelled` | Oui | `pending` | transitions `03-etats.md` | Non | Par les services | |
| WorkflowStepInstance | assignee_user | FK User | Si approbateur personne | | | Non | Non | |
| WorkflowStepInstance | assignee_unit | FK Unit | Si approbateur unité | | | Non | Non | Tâche affectée à l'unité |
| WorkflowStepInstance | task | FK Task | Non | créée à l'activation | `PROTECT` ; rappel seulement | Non | Non | Annuler la tâche ne décide pas |
| WorkflowStepInstance | decided_by | FK User | À la décision | | ≠ demandeur ; porteur de `approve` | Non | Non | Décision nominative |
| WorkflowStepInstance | decided_at, comment | datetime, texte 2 000 | À la décision | | rejet : commentaire obligatoire | **Oui** (commentaire) | Non | |
| WorkflowStepInstance | created_at | datetime | Oui | auto | | Non | Non | |

## Schéma du formulaire (`form_schema`)

Liste ordonnée de champs, validée par le service à la publication :

| Clé | Type | Obligatoire | Règle |
|-----|------|-------------|-------|
| `code` | texte | Oui | minuscules, chiffres et `_`, unique dans le formulaire |
| `label` | texte 120 | Oui | affiché à la saisie |
| `type` | `text` / `long_text` / `number` / `date` / `boolean` / `select` | Oui | liste fermée |
| `required` | booléen | Oui | défaut faux |
| `choices` | liste de textes | Si `select` | au moins deux valeurs |
| `is_sensitive` | booléen | Oui | masqué sans `workflows.view_sensitive_instance` |
| `order` | entier | Oui | contigu |

Aucune formule, aucun script, aucun champ calculé (RG du cadrage).

## Contraintes et index

- `WorkflowDefinition(entity, code, version)` unique ; `WorkflowStep(definition, order)` unique ;
  `WorkflowStepInstance(instance, step)` unique.
- `approver_user` XOR `approver_unit` (CheckConstraint) ; `assignee_user` XOR `assignee_unit` selon le type d'étape.
- Index : `WorkflowDefinition(entity, status)`, `WorkflowInstance(entity, status)`,
  `WorkflowInstance(requester, status)`, `WorkflowStepInstance(assignee_user, status)`,
  `WorkflowStepInstance(assignee_unit, status)`.
- Une définition publiée ou retirée n'est jamais supprimée ; une instance n'est jamais supprimée.

## Configuration

- Aucune liste de valeurs propre au module : les types de champ sont une liste fermée du code.
- Séquences : `workflows.instance` → `WF-{YYYY}-{SEQ:5}`, remise à zéro annuelle, sans trou.
- Paramètre `workflows.reminder_days` (entier, 3) : jours avant rappel d'une étape en attente (tâche 12), sans changement d'état.
