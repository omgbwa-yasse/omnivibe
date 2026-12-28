# Add-on `calendar_recurrence`

Parent : **calendar**. Statut : facultatif.

événements récurrents par règle RRULE complète (fréquence, intervalle, jours, fin) avec exceptions ; occurrences créées dans l'agenda.

- Écran : `/apps/calendar_recurrence` (écran générique du kit sectoriel).
- API : `/api/v1/calendar_recurrence/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `calendar_recurrence.view`, `calendar_recurrence.manage`, `calendar_recurrence.operate`.
- Tests : `addons/calendar_recurrence/tests`.
