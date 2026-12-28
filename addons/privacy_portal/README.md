# Add-on `privacy_portal`

Parent : **privacy**. Statut : facultatif.

demandes des personnes en ligne (accès, rectification, effacement…) depuis le portail, suivi de leur réponse.

- Écran : `/apps/privacy_portal` (écran générique du kit sectoriel).
- API : `/api/v1/privacy_portal/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `privacy_portal.view`, `privacy_portal.manage`, `privacy_portal.operate`.
- Tests : `addons/privacy_portal/tests`.
