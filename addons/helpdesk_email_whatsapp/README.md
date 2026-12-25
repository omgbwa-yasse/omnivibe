# Add-on — Tickets par e-mail et WhatsApp (`helpdesk_email_whatsapp`)

Parents : **Helpdesk** et **73 Communication**. Statut : facultatif.

- **Ce qu'il fait** : un message reçu dans la boîte de réception, sur un canal de P01, ouvre un ticket (titre = objet ou premiers mots, expéditeur dans la description). Les messages suivants du client s'ajoutent au ticket. La réponse publique d'un technicien repart au client par le même canal ; la résolution le prévient (P03). Les notes internes ne partent jamais.
- **Réglages** : P01 `channels` (`email,whatsapp` par défaut), P02 `category_code`, P03 `notify_resolved`.
- **API** : `GET helpdesk_email_whatsapp/links?entity=`.
- Le demandeur du ticket est un compte technique « Boîte de réception » ; le client reste visible dans la conversation liée.
