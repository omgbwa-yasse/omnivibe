# Add-on `privacy_consents`

Parent : **privacy**. Statut : facultatif.

registre des consentements par personne et par traitement : recueil, preuve, retrait, vérification par les autres modules.

- Écran : `/apps/privacy_consents` (écran générique du kit sectoriel).
- API : `/api/v1/privacy_consents/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `privacy_consents.view`, `privacy_consents.manage`, `privacy_consents.operate`.
- Tests : `addons/privacy_consents/tests`.
