# Changelog — 5 Notifications

## [0.1.0] — 2026-11-29

### Ajouté
- Centre de notifications : cloche avec compteur, page `/notifications`, lecture au clic, « tout marquer comme lu ».
- 7 notifications : courrier imputé, tâche affectée, invitation, réponse, changement d'horaire, retrait, annulation.
- Copie par courriel (P01), types désactivables (P02), purge des notifications lues (P03, commande `notifications_purge`).
- Contrôle C01 (serveur SMTP).
- L'Agenda publie désormais `declined_ids` dans ses événements, pour ne pas prévenir les participants qui ont refusé.

### Limites
- Rappels de l'Agenda par courriel, SMS, WhatsApp et push : non livrés.
