# Add-on `helpdesk_discovery`

Parent : **helpdesk**. Statut : facultatif.

inventaire automatique du parc informatique : agent qui remonte matériel, système et logiciels, rapprochement avec le parc.

- Écran : `/apps/helpdesk_discovery` (écran générique du kit sectoriel).
- API : `/api/v1/helpdesk_discovery/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `helpdesk_discovery.view`, `helpdesk_discovery.manage`, `helpdesk_discovery.operate`.
- Tests : `addons/helpdesk_discovery/tests`.
