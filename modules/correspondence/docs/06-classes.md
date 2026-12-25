# 116 Correspondances — Étape 6 : diagramme de classes

Statut : validé (« finalise », 29/11/2026).

Objets communs référencés (jamais recopiés) : `Contact` (module 9, nommé `contacts.Party` dans le skill), `Entity`, `Unit`, `Position` (module 1), `User` (module 2), `AuditLog` (module 6).

```mermaid
classDiagram
  class OmniModel {
    <<abstract, noyau>>
    UUID id
    Entity entity
    datetime created_at
    User created_by
    datetime updated_at
    User updated_by
  }
  class Mail {
    string number
    Direction direction
    date date
    string subject
    string their_reference
    Channel channel
    Priority priority
    bool confidential
    Status status
    date due_on
    text summary
    text dismissal_reason
    datetime closed_at
    +overdue() bool
  }
  class MailCounter {
    Entity entity
    string direction
    int year
    int last
  }
  class Contact { <<module 9>> }
  class Unit { <<module 1>> }
  class AuditLog { <<module 6>> }

  OmniModel <|-- Mail
  Mail "*" --> "1" Contact : correspondent
  Mail "*" --> "0..1" Unit : assigned_unit
  Mail "0..1" --> "0..1" Mail : in_reply_to / reply
  MailCounter "*" --> "1" Entity
  AuditLog "*" ..> "1" Mail : object_id
```

Une réponse par courrier entrant au MVP (relation `in_reply_to` unique côté entrant, H1 du cadrage).

## Dictionnaire de données

| Classe | Champ | Type | Obligatoire | Contraintes | Sensible | Description |
|--------|-------|------|-------------|-------------|----------|-------------|
| Mail | id | UUID | oui | clé primaire | non | Identifiant |
| Mail | entity | FK Entity | oui | cloisonnement | non | Entité propriétaire |
| Mail | number | char(20) | oui | unique par entité ; non modifiable | non | `IN-2026-00001`, `OUT-2026-00001` |
| Mail | direction | enum `in`/`out` | oui | non modifiable | non | Sens |
| Mail | date | date | oui | non modifiable | non | Date de réception ou d'envoi |
| Mail | correspondent | FK Contact | oui | même entité ; PROTECT | non (le contact porte ses propres données) | Expéditeur ou destinataire |
| Mail | subject | char(255) | oui | non vide | **oui si confidentiel** | Objet |
| Mail | their_reference | char(100) | non | — | non | Référence de l'expéditeur |
| Mail | channel | enum post/email/hand/courier | oui | défaut post | non | Canal |
| Mail | priority | enum normal/urgent | oui | défaut normal | non | Priorité |
| Mail | confidential | bool | oui | défaut faux | non | Restreint l'accès à l'objet et au résumé |
| Mail | status | enum (6 états) | oui | changé par les services seulement | non | Voir étape 3 |
| Mail | assigned_unit | FK Unit | non | même entité ; obligatoire si `assigned`/`in_progress` | non | Entrant : unité d'imputation. Sortant de réponse (A07) : unité qui l'a rédigé, pour qu'un poste limité à son unité voie et clôture sa réponse |
| Mail | due_on | date | non | ≥ `date` | non | Échéance de réponse |
| Mail | in_reply_to | FK Mail (unique) | non | entrant de la même entité | non | Courrier auquel répond ce sortant |
| Mail | summary | text | non | — | **oui si confidentiel** | Résumé |
| Mail | dismissal_reason | text | si `dismissed` | CheckConstraint | non | Motif du classement sans suite |
| Mail | closed_at | datetime | si `closed` | — | non | Date de clôture |
| Mail | created_by / updated_by | FK User | oui / oui | — | non | Auteurs |
| MailCounter | entity, direction, year | FK, char(3), int | oui | unique ensemble | non | Clé du compteur |
| MailCounter | last | int | oui | ≥ 0 ; verrou `select_for_update` | non | Dernier numéro attribué |

Contraintes en base : `UniqueConstraint(entity, number)`, `UniqueConstraint(in_reply_to)`, `CheckConstraint(status != dismissed OR dismissal_reason != '')`, `CheckConstraint(due_on IS NULL OR due_on >= date)`. Index : `(entity, status)`, `(entity, due_on)`, `(entity, assigned_unit, status)`.
