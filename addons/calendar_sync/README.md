# Synchronisation Google Agenda et Outlook

L'agenda personnel du module 10 recopié dans les deux sens.

- Chaque utilisateur relie son compte (OAuth ; jetons chiffrés par `omni.core.secrets`, donc `OMNI_SECRETS_KEY` en production).
- Toutes les 10 min : changements extérieurs d'abord (syncToken Google, delta Graph), puis événements Omni modifiés ; `EventLink` évite les allers-retours.
- Adresse ICS privée `/api/v1/calendar_sync/feed/<jeton>.ics` (lecture seule), changeable depuis l'écran.
- Applications OAuth à enregistrer : redirection `<OMNI_PUBLIC_API_URL>/calendar_sync/oauth/google|microsoft/callback`.
