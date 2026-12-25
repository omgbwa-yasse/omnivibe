# Add-on — Envoi des liens de paiement (`payments_links`)

Parent : **Paiements**. Requiert : add-on **Paiement mobile** ; SMS et WhatsApp demandent aussi l'add-on **SMS et WhatsApp**. Statut : facultatif.

- **Ce qu'il fait** : sur la fiche d'un encaissement en attente, le bouton « Envoyer » adresse le lien de paiement au client par SMS, WhatsApp ou e-mail, au numéro ou à l'adresse de sa fiche (ou à celui saisi). Le lien en cours est réutilisé ; chaque envoi est tracé.
- **Réglages** : P01 `default_channel`, P02 `text` (variables `{entity}`, `{amount}`, `{label}`, `{link}`, `{expires}`), P03 `max_per_day` (3).
- **API** : `GET|POST payments_links/payments/<id>/send`.
