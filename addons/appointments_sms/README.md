# Add-on — Rappels SMS des rendez-vous (`appointments_sms`)

Parent : **Rendez-vous**. Requiert : add-on **SMS et WhatsApp**. Statut : facultatif.

- **Ce qu'il fait** : confirmation à la réservation, rappel P02 heures avant (la veille par défaut), avis d'annulation si un message était déjà parti. Un message par rendez-vous et par type.
- **Réglages** : P01 `channel`, P02 `hours_before`, P03 `send_confirmation`, P04 `reminder_text` (variables `{name}`, `{service}`, `{date}`, `{time}`, `{provider}`).
- **API** : `GET appointments_sms/messages?entity=`.
- **Écran** : `/appointments-sms` (bouton « Rappels SMS » de l'application Rendez-vous).
- **Commande planifiée** : `python manage.py appointments_sms_reminders` (toutes les 15 minutes).
