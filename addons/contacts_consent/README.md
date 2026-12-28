# Add-on `contacts_consent`

Parent : **contacts**. Statut : facultatif.

préférences de contact par canal (courriel, SMS, WhatsApp, appel, courrier) : accord, refus, preuve et historique ; vérifiées avant tout envoi.

- Écran : `/apps/contacts_consent` (écran générique du kit sectoriel).
- API : `/api/v1/contacts_consent/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `contacts_consent.view`, `contacts_consent.manage`, `contacts_consent.operate`.
- Tests : `addons/contacts_consent/tests`.
