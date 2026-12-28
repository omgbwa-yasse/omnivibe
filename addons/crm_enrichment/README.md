# Add-on `crm_enrichment`

Parent : **crm**. Statut : facultatif.

enrichissement des pistes : société retrouvée par le domaine du courriel, identifiants légaux et site repris de la fiche contact, téléphones normalisés.

- Écran : `/apps/crm_enrichment` (écran générique du kit sectoriel).
- API : `/api/v1/crm_enrichment/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `crm_enrichment.view`, `crm_enrichment.manage`, `crm_enrichment.operate`.
- Tests : `addons/crm_enrichment/tests`.
