# SMS et WhatsApp (add-on de `notifications`)

Chaque notification d'Omni peut aussi partir par SMS ou par WhatsApp, au choix de chaque personne. Les autres modules peuvent aussi écrire à un client avec `services.send(entity_id=…, phone=…, body=…, channel="sms"|"whatsapp", source="…")`.

## Pour l'utilisateur
Sur `/notifications`, la carte « SMS et WhatsApp » permet de :
- choisir son canal : seulement dans Omni, SMS ou WhatsApp ;
- donner son numéro (les numéros locaux reçoivent l'indicatif P04, 237 par défaut) ;
- s'envoyer un message de test ;
- voir ses derniers envois. Un administrateur des notifications voit tous les envois de l'entité.

## Branchement
Le module Notifications expose `services.CHANNELS`. L'add-on s'y inscrit au démarrage. Après chaque notification validée en base, il envoie une copie si le destinataire a choisi un canal et donné un numéro. Un échec chez le fournisseur ne bloque jamais l'action métier : le message reste dans le journal (`OutboundMessage`), et la tâche `sms_retry` le renvoie toutes les 10 minutes, au plus 3 fois, pendant 24 h.

## Fournisseurs (réglage P01)
| Valeur | SMS | WhatsApp | Variables d'environnement |
|---|---|---|---|
| `demo` | oui | oui | aucune : rien ne part, le message est seulement inscrit au journal |
| `twilio` | oui | oui | `OMNI_TWILIO_SID`, `OMNI_TWILIO_TOKEN`, `OMNI_TWILIO_FROM`, `OMNI_TWILIO_WHATSAPP_FROM` |
| `africastalking` | oui | non | `OMNI_AT_USERNAME` (`sandbox` pour le bac à sable), `OMNI_AT_API_KEY`, `OMNI_AT_SENDER` (facultatif) |
| `whatsapp_cloud` | non | oui | `OMNI_WHATSAPP_TOKEN`, `OMNI_WHATSAPP_PHONE_ID` |

Les clés ne vont jamais dans la base ni dans le code. Si une clé manque, l'envoi est marqué « Échec », avec le nom de la variable manquante.
