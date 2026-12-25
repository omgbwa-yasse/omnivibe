# 10 Calendrier — Étape 6 : diagramme de classes et dictionnaire de données

Statut : **validé** (29/11/2026, « finalise »). Références : `02-fonctionnalites.md`, `03-configuration.md`, `05-etats.md`.

Objets communs réutilisés, jamais recréés : `org.Entity`, `org.Unit`, utilisateur Django (`auth.User`). Les participants externes ne sont pas des `contacts.Party` : le cadrage exclut la dépendance à 9 Contacts (texte libre, anonymisé selon RG15).

```mermaid
classDiagram
  class Entity
  class Unit
  class User
  class Calendar {
    +UUID id
    +Kind kind
    +str name
    +str color
    +Visibility visibility
    +bool is_active
  }
  class EventCategory {
    +str code
    +dict labels
    +str color
    +bool counts_as_busy
    +int order
    +bool is_active
  }
  class Event {
    +UUID id
    +str title
    +str description
    +str location
    +datetime start
    +datetime end
    +bool all_day
    +Status status
    +Visibility visibility
    +str cancel_reason
    +datetime cancelled_at
  }
  class EventParticipant {
    +Response response
    +str external_name
    +str external_email
    +str comment
    +datetime answered_at
    +datetime anonymised_at
  }
  class Reminder {
    +int minutes_before
    +datetime acknowledged_at
  }
  Entity "1" --> "*" Calendar
  Unit "0..1" --> "*" Calendar : owner_unit
  User "0..1" --> "*" Calendar : owner_user
  Calendar "1" --> "*" Event
  EventCategory "0..1" --> "*" Event
  User "1" --> "*" Event : organizer
  Event "1" --> "*" EventParticipant
  User "0..1" --> "*" EventParticipant : user (interne)
  Event "1" --> "*" Reminder
  User "1" --> "*" Reminder
```

## Dictionnaire de données

| Classe | Champ | Type | Obligatoire | Défaut | Contraintes | Sensible | Traduisible | Modifiable selon l'état | Description |
|--------|-------|------|-------------|--------|-------------|----------|-------------|-------------------------|-------------|
| Calendar | id | UUID | Oui | auto | PK | Non | Non | — | `OmniModel` |
| Calendar | entity | FK Entity | Oui | — | cloisonnement | Non | Non | Non | |
| Calendar | kind | `personal` / `unit` / `entity` | Oui | — | | Non | Non | Non (verrouillé) | RG01, RG02 |
| Calendar | owner_user | FK User | Si personnel | — | unique (entity, owner_user) si personnel | Non | Non | Non | |
| Calendar | owner_unit | FK Unit | Si unité | — | unité de la même entité | Non | Non | Non | |
| Calendar | name | texte 120 | Oui | nom de la personne / unité / entité | | Non | Non | Oui | |
| Calendar | color | texte 7 (`#RRGGBB`) | Oui | `#2563eb` | format hex | Non | Non | Oui | |
| Calendar | visibility | `members` / `entity` | Oui | `members` (unité), `entity` (entité, personnel) | | Non | Non | Oui | Qui voit le calendrier |
| Calendar | is_active | booléen | Oui | vrai | désactivation : RG03 | Non | Non | Oui | |
| EventCategory | (base `OmniReferenceModel`) | code, labels, order, is_active | Oui | 6 valeurs livrées | unique (entity, code) | Non | Oui (labels) | — | Liste de valeurs 3.2 |
| EventCategory | color | texte 7 | Oui | | format hex | Non | Non | Oui | |
| EventCategory | counts_as_busy | booléen | Oui | faux (vrai : absence) | | Non | Non | Oui | F03 1b |
| Event | id | UUID | Oui | auto | PK | Non | Non | — | |
| Event | calendar | FK Calendar | Oui | personnel de l'organisateur | même entité, actif | Non | Non | Avant annulation | |
| Event | title | texte 200 | Oui | — | non vide | **Oui** (privé) | Non | Avant annulation | Masqué si privé (RG13) |
| Event | description | texte 5 000 | Non | | | **Oui** | Non | Avant annulation ; seul champ, avec la catégorie, modifiable après la fin | |
| Event | location | texte 200 | Non | | | **Oui** | Non | Avant annulation et avant la fin | |
| Event | category | FK EventCategory | Non | | même entité | Non | Non | Avant annulation | |
| Event | start, end | datetime UTC | Oui | P01 | end > start (CheckConstraint) ; durée ≤ P10 | Non | Non | Avant la fin | RG05, RG06, RG11 |
| Event | all_day | booléen | Oui | faux | | Non | Non | Avant la fin | |
| Event | status | `tentative` / `confirmed` / `cancelled` | Oui | `confirmed` | transitions `05-etats.md` | Non | Non | Par les services | |
| Event | visibility | `public` / `private` | Oui | P07 | | Non | Non | Avant annulation | |
| Event | organizer | FK User | Oui | auteur | | Non | Non | Non | |
| Event | cancel_reason, cancelled_at | texte 500, datetime | À l'annulation | | motif obligatoire | Non | Non | Non | RG08 |
| Event | created_by, updated_by, created_at, updated_at | | | | | Non | Non | | `OmniModel` |
| EventParticipant | event | FK Event | Oui | | | Non | Non | | |
| EventParticipant | user | FK User | Interne | | unique (event, user) ; compte actif de l'entité | Non | Non | Non | |
| EventParticipant | external_name, external_email | texte 120, email | Externe | | user OU external_name (CheckConstraint) | **Oui** (personnel) | Non | Oui | Anonymisés après P13 jours (RG15) |
| EventParticipant | response | `invited` / `accepted` / `declined` / `tentative` | Oui | `invited` | transitions `05-etats.md` | Non | Non | Avant le début | RG09, RG10 |
| EventParticipant | comment | texte 500 | Non | | | Non | Non | Avant le début | |
| EventParticipant | answered_at, anonymised_at | datetime | Non | | | Non | Non | Système | |
| Reminder | event, user | FK | Oui | | unique (event, user, minutes_before) ; 5 au plus par personne | Non | Non | | |
| Reminder | minutes_before | entier | Oui | P02 | parmi les valeurs de P02 | Non | Non | Oui | RG12 |
| Reminder | acknowledged_at | datetime | Non | | | Non | Non | Système | |

Index : `Event(entity, start)`, `Event(calendar, start)`, `EventParticipant(user, response)`, `Reminder(user, acknowledged_at)`.
