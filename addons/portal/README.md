# Espace client en ligne (add-on `portal` de `contacts`)

Un espace en ligne pour les clients, usagers, parents et locataires : `/espace-client/<id de l'entité>`.

## Connexion
- Pas de mot de passe. Le client saisit l'adresse électronique ou le numéro de sa fiche contact et reçoit un code à 6 chiffres : par courriel, ou par SMS si l'add-on `notifications_sms_whatsapp` est installé.
- Le code vaut 10 minutes (P02) et tombe après 5 essais faux. Au plus 5 codes par heure et par contact.
- La réponse est la même, que l'adresse soit connue ou non : le portail ne révèle pas qui est client.
- Seules des empreintes SHA-256 du code et de la clé de connexion sont gardées en base. La clé de connexion reste dans un cookie httpOnly propre à l'entité. Elle dure 7 jours (P03).

## Contenu
- Toute fiche d'une application installée qui pointe vers le contact apparaît sur le portail : paiements, scolarité, location, billets, dossiers, etc. Pour chacune, le portail montre le libellé, l'état, la date, le montant et les fichiers joints, qui s'ouvrent dans le lecteur intégré.
- Ne vont jamais sur le portail :
  - les applications internes (RH, paie, comptabilité, messageries, audit, IA…) ;
  - les champs de notes, de coûts, de marges ou d'informations médicales.
- « À payer » : un encaissement en attente se paie en un clic, si l'add-on `payments_mobile_money` est installé.
- D'autres add-ons ajoutent leurs propres rubriques avec `addons.portal.services.SECTIONS`.

## Pour les add-ons (liaisons)
- `services.SECTIONS` : ajouter une rubrique ; `HIDDEN_KINDS` : masquer la liste brute qu'elle remplace ; `FILTERS` : filtrer une liste (pas de facture brouillon).
- `billing.PAYABLES` : rendre un type de fiche payable en ligne. Il faut fournir le montant dû, le libellé et l'action une fois payé. Le paiement passe par Payments + mobile money, avec le compte technique `omni.portal`, qui n'a que les droits demandés. Les factures de Ventes sont payables d'office.
- `forms.FORMS` : un formulaire que le client remplit (signaler un incident…).
- `shop.OFFERS` : une page publique de réservation ou de vente, `/reserver/<entité>/<offre>`. Le parcours : catalogue, choix dépendants (créneau, arrêts), coordonnées, commande `OnlineOrder` réservée 30 minutes, paiement, émission. Si l'émission échoue après le paiement, la commande passe « À rembourser ». Le contact est retrouvé par son adresse ou son numéro, ou créé.
- Après le paiement, la page `/payer` ramène le client à sa commande ou à son espace (`payments_mobile_money.RETURN_URLS`).

## API publique
`/api/v1/client_portal/<entité>` : `code`, `login`, `me` (GET ; DELETE pour se déconnecter), `pay/<type>/<id>`, `form/<formulaire>`, `file/<type>/<id>/<champ>`. Sans connexion : `shop/<offre>`, `shop/<offre>/<article>/options/<champ>`, `order/<jeton>`. La clé de connexion passe dans l'en-tête `X-Portal-Session`. Au plus 60 appels par minute et par adresse IP.

## Démo
`python manage.py seed_portal_demo` crée la « Famille Essomba » (famille.essomba@example.org), avec 35 000 FCFA à payer. En développement, le code arrive dans la console du serveur.
