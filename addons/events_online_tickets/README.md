# Billetterie en ligne (liaison Événements → Espace client, Paiement mobile)

Page publique : `/reserver/<entité>/billetterie`.
- On y trouve les types de billets en vente des événements publiés, avec les places restantes.
- Le public choisit, donne son nom et son téléphone ou son courriel, puis paie par mobile money.
- Les billets ne sont émis qu'une fois le paiement confirmé : `events.sell_tickets` revérifie la jauge, puis la facture est soldée. Les codes sont envoyés par courriel, ou par SMS avec `notifications_sms_whatsapp`.
- Si la jauge est atteinte entre la commande et le paiement, la commande passe « À rembourser » : le paiement est reçu, les billets ne sont pas émis.

Le contrôle à l'entrée reste celui du module Événements (code du billet).
