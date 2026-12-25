# 13 Projets — Étape 4 : diagramme de classes et dictionnaire de données

Statut : **validé** (29/11/2026). Références : `01-cadrage.md`, `02-activites.md`, `03-etats.md`.

Objets communs réutilisés, jamais recréés : `org.Entity`, `org.Unit`, utilisateur Django (`auth.User`), `tasks.Task` (module 12). Aucun objet de 9 Contacts n'est requis : les membres sont des comptes internes.

```mermaid
classDiagram
  class Entity
  class Unit
  class User
  class Task
  class Project {
    +UUID id
    +str code
    +str name
    +str description
    +Status status
    +date start_date
    +date end_date
    +Decimal budget_amount
    +str currency
    +datetime closed_at
    +str cancel_reason
    +datetime cancelled_at
  }
  class ProjectMember {
    +Role role
    +datetime joined_at
  }
  class Milestone {
    +str name
    +date due_date
    +Status status
    +int order
    +datetime reached_at
  }
  class ProjectTask {
    +datetime linked_at
  }
  class BudgetEntry {
    +date incurred_on
    +str label
    +Decimal amount
    +str category
  }
  Entity "1" --> "*" Project
  Unit "0..1" --> "*" Project : carrying_unit
  User "1" --> "*" Project : manager
  Project "1" --> "*" ProjectMember
  User "1" --> "*" ProjectMember
  Project "1" --> "*" Milestone
  Project "1" --> "*" ProjectTask
  Task "1" --> "0..1" ProjectTask
  Milestone "0..1" --> "*" ProjectTask
  Project "1" --> "*" BudgetEntry
  User "1" --> "*" BudgetEntry : entered_by
```

## Dictionnaire de données

| Classe | Champ | Type | Obligatoire | Défaut | Contraintes | Sensible | Modifiable selon l'état | Description |
|--------|-------|------|-------------|--------|-------------|----------|-------------------------|-------------|
| Project | id | UUID | Oui | auto | PK | Non | — | `OmniModel` |
| Project | entity | FK Entity | Oui | — | cloisonnement | Non | Non | |
| Project | code | texte 20 | Oui | séquence `PRJ-{YYYY}-{SEQ:4}` | unique (entity, code) ; immuable | Non | Non | A01 |
| Project | name | texte 200 | Oui | — | non vide | Non | Oui (sauf clos/annulé) | |
| Project | description | texte 5 000 | Non | | | Non | Oui (sauf clos/annulé) | |
| Project | status | `draft` / `active` / `on_hold` / `closed` / `cancelled` | Oui | `draft` | transitions `03-etats.md` | Non | Par les services | |
| Project | start_date, end_date | date | Oui | — | `end_date >= start_date` | Non | Oui (sauf clos/annulé) | Dates prévues |
| Project | budget_amount | décimal (14,2) | Oui | 0 | `>= 0` | **Oui** | Oui avec `change_budget` | Budget prévu |
| Project | currency | texte 3 | Oui | devise de l'entité | ISO 4217 ; pas de conversion | Non | Non après la première dépense | |
| Project | manager | FK User | Oui | auteur | compte actif de l'entité | Non | Oui (sauf clos/annulé) | Un seul chef |
| Project | carrying_unit | FK Unit | Non | — | unité de la même entité | Non | Oui (sauf clos/annulé) | H2 |
| Project | closed_at | datetime | À la clôture | | | Non | Non | A13 |
| Project | cancel_reason, cancelled_at | texte 500, datetime | À l'annulation | | motif obligatoire | Non | Non | A14 |
| ProjectMember | project | FK Project | Oui | | cascade | Non | Non | |
| ProjectMember | user | FK User | Oui | | unique (project, user) ; compte actif | Non | Non | |
| ProjectMember | role | `manager` / `member` / `observer` | Oui | `member` | un seul `manager` par projet | Non | Oui | Le chef est aussi membre |
| ProjectMember | joined_at | datetime | Oui | auto | | Non | Non | |
| Milestone | project | FK Project | Oui | | cascade ; projet ouvert | Non | Non | |
| Milestone | name | texte 200 | Oui | — | non vide | Non | Oui (projet ouvert) | |
| Milestone | due_date | date | Oui | — | `>= project.start_date` | Non | Oui (projet ouvert) | |
| Milestone | status | `pending` / `reached` / `missed` | Oui | `pending` | transitions `03-etats.md` | Non | Par les services | |
| Milestone | order | entier | Oui | fin de liste | unique (project, order) ; contigu | Non | Oui (A07) | |
| Milestone | reached_at | datetime | Au statut `reached` | | | Non | Non | |
| ProjectTask | project | FK Project | Oui | | cascade | Non | Non | |
| ProjectTask | task | FK Task | Oui | | unique (task) ; même entité ; `PROTECT` | Non | Non | Une tâche, un projet (H3) |
| ProjectTask | milestone | FK Milestone | Non | | jalon du même projet | Non | Oui | |
| ProjectTask | linked_at | datetime | Oui | auto | | Non | Non | |
| BudgetEntry | project | FK Project | Oui | | cascade ; projet non clos/annulé | Non | Non | |
| BudgetEntry | incurred_on | date | Oui | aujourd'hui | | Non | Non | Immuable après création |
| BudgetEntry | label | texte 200 | Oui | — | non vide | Non | Non | |
| BudgetEntry | amount | décimal (14,2) | Oui | — | `> 0` | **Oui** | Non | Même devise que le projet |
| BudgetEntry | category | texte 80 | Non | | | Non | Non | Liste libre en MVP |
| BudgetEntry | entered_by | FK User | Oui | auteur | | Non | Non | |
| BudgetEntry | created_at | datetime | Oui | auto | | Non | Non | Une correction = nouvelle ligne |

## Contraintes et index

- `Project.code` unique par entité ; `ProjectMember(project, user)` unique ; `Milestone(project, order)` unique ;
  `ProjectTask.task` unique.
- Un seul membre `manager` par projet (contrainte applicative dans le service, pas d'index partiel nécessaire).
- Index : `Project(entity, status)`, `Project(entity, manager)`, `Milestone(project, order)`,
  `ProjectTask(project)`, `BudgetEntry(project, incurred_on)`.
- Suppression : jamais de suppression d'un projet, d'un jalon ou d'une dépense ; seuls les liens `ProjectTask`
  peuvent être retirés (la tâche 12 reste intacte).

## Configuration

- Aucune liste de valeurs propre au module en MVP : la catégorie de dépense est un texte libre.
- Séquences : `projects.project` → `PRJ-{YYYY}-{SEQ:4}`, remise à zéro annuelle, sans trou.
- Paramètre `projects.warn_budget_overrun` (booléen, vrai) : émet `project.budget_overrun` sans bloquer la saisie.
