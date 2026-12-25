# 10 Calendrier (`calendar`)

Agendas personnels, d'unité et d'entité : événements, invitations et réponses, chevauchements, rappels, événements privés, export iCalendar, rapports.

- **Dépendances** : aucune hors noyau (profondeur 0).
- **Add-ons facultatifs prévus** : `calendar_recurrence`, `calendar_sync` (Google, Outlook), `calendar_rooms`, `calendar_video`.
- **Configuration requise** (contrôles du module configuré) :
  - C01 fuseau horaire valide ;
  - C02 heures ouvrées cohérentes ;
  - C03 au moins une catégorie active ;
  - C04 agenda de l'entité, simple rappel non bloquant.

## Installation

```bash
# .env : ajouter calendar à OMNI_ENABLED_MODULES
python manage.py migrate                 # tables + 6 catégories par entité (migration de données)
python tools/compilemessages.py
python manage.py seed_calendar_demo      # après seed_correspondence_demo
```

Tâche quotidienne (RG15, anonymisation des participants externes) : `python manage.py calendar_anonymise`, à planifier à 02:30.

## Interfaces exposées

**API** `/api/v1/calendar/…`

| Méthode | Chemin | Rôle |
|---------|--------|------|
| GET / POST | `calendars` | Calendriers visibles (le calendrier personnel est créé à la première lecture) ; création d'un calendrier d'unité ou d'entité |
| PATCH | `calendars/{id}` | Nom, couleur, visibilité |
| POST | `calendars/{id}/deactivate`, `calendars/{id}/reactivate` | Désactivation et réactivation |
| GET | `calendars/context` | Droits, catégories, personnes, paramètres d'affichage, rappels dus |
| GET / POST | `events` | Période, filtres ; création |
| GET / PATCH | `events/{id}` | Détail avec `allowed_actions` ; modification |
| POST | `events/{id}/confirm`, `cancel`, `answer`, `reminders` | Transitions, réponse, rappels personnels |
| GET | `events/{id}/history`, `events/{id}/ics`, `events/export` | Historique, export iCalendar |
| POST | `events/conflicts` | Chevauchements avant enregistrement |
| POST | `reminders/{id}/acknowledge` | Acquitter un rappel |
| GET | `reports` | Rapports R01 et R02 |

Les heures sans fuseau sont lues dans le fuseau de l'entité (P11). Les réponses donnent les heures dans ce fuseau, avec leur décalage.

**Configuration** : `/api/v1/config/calendar/settings|status` (P01–P13, C01–C04), écran `/settings/calendar`.

**Événements** (bus, après commit) : `calendar.calendar_created`, `calendar.event_created`, `calendar.event_updated`, `calendar.event_cancelled`, `calendar.invitation_answered`, `calendar.participant_removed`. Les charges utiles listent les destinataires (`participant_ids`), pour que le module 5 Notifications puisse envoyer N01–N05.

**Outils MCP prévus** : `list_my_events`, `find_free_slots`, `list_calendars` (lecture), `create_event`, `answer_invitation` (écriture).

## Documentation

`docs/01-cadrage.md` → `07-tracabilite.md`, `docs/utilisateur.md`, `docs/administration.md`.
