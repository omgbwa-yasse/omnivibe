# Add-on — Relances SMS et WhatsApp (`collections_sms`)

Parent : **126 Recouvrement**. Requiert : add-on **SMS et WhatsApp** (`notifications_sms_whatsapp`). Statut : facultatif.

- **Ce qu'il fait** : une relance au canal « SMS » part vraiment au numéro du client (fiche Contacts), par SMS ou WhatsApp. Avec l'add-on Paiement mobile, le message porte un lien de paiement pour le montant échu. Une relance n'est envoyée qu'une fois ; un client sans numéro est signalé et relancé plus tard.
- **Réglages** : P01 `channel` (sms, whatsapp), P02 `payment_link`, P03 `max_length`.
- **API** : `GET collections_sms/messages?entity=`, `POST collections_sms/messages/<id>/retry`.
- **Écran** : `/collections/sms` (bouton « Relances SMS » de la page des relances).
- **Commande** : `python manage.py collections_sms_retry`.
