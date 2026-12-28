# Add-on `contacts_enrichment`

Parent : **contacts**. Statut : facultatif.

identifiants légaux (NIU, RCCM), site web et réseaux sociaux des contacts, contrôlés et normalisés ; domaine déduit du courriel.

- Écran : `/apps/contacts_enrichment` (écran générique du kit sectoriel).
- API : `/api/v1/contacts_enrichment/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `contacts_enrichment.view`, `contacts_enrichment.manage`, `contacts_enrichment.operate`.
- Tests : `addons/contacts_enrichment/tests`.
