# 5 Notifications

Module du noyau. Il prévient les utilisateurs de ce qui les concerne dans les autres modules : centre de notifications dans l'application et, en option, copie par courriel.

- **Dépendances** : 2 Utilisateurs (noyau). Aucun module métier : les règles écoutent les événements du bus par leur nom et lisent seulement leurs données et la structure organisationnelle. Un module absent n'envoie simplement rien.
- **Installation** : `notifications` dans `OMNI_ENABLED_MODULES`, puis `python manage.py migrate`.
- **Courriel** : renseigner `EMAIL_HOST` (et `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`, `OMNI_FRONTEND_URL`). Sans serveur, les courriels sont écrits dans la console.
- **Tâche planifiée** : `python manage.py notifications_purge` chaque nuit.

## Notifications livrées

| Code | Événement | Destinataires |
|------|-----------|---------------|
| `mail_assigned` | `mail.assigned` | Membres de l'unité imputée |
| `task_assigned` | `task.created`, `task.assigned` | Personne affectée, sinon membres de l'unité (pas pour une tâche créée automatiquement depuis un courrier : le courrier a déjà notifié) |
| `calendar_invitation` | `calendar.event_created` | Participants internes |
| `calendar_answer` | `calendar.invitation_answered` | Organisateur |
| `calendar_rescheduled` | `calendar.event_updated` avec changement d'horaire | Participants qui n'ont pas refusé |
| `calendar_removed` | `calendar.participant_removed` | Participant retiré |
| `calendar_cancelled` | `calendar.event_cancelled` | Participants et organisateur |

L'auteur de l'action n'est jamais notifié. Ajouter une notification = ajouter une règle dans `rules.py`.

## API

`GET /api/v1/notifications[?unread=true]`, `GET …/unread-count`, `POST …/{id}/read`, `POST …/read-all`. Chacun ne voit que les siennes.

## Documentation

[docs/02-fonctionnalites.md](docs/02-fonctionnalites.md), [docs/07-tracabilite.md](docs/07-tracabilite.md), [docs/utilisateur.md](docs/utilisateur.md), [docs/administration.md](docs/administration.md).
