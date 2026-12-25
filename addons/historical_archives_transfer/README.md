# Add-on « Versement des archives courantes » (136 ← 14)

Verse dans les Archives historiques (136) les documents de l'Archivage (14) dont le sort final est
« conserver » (et, selon P32, les documents « à trier » échus). Les fichiers sont copiés avec leur empreinte
SHA-256, recontrôlée à l'arrivée ; 14 garde son exemplaire.

- `GET /api/v1/historical_archives_transfer/candidates?entity=` : documents prêts, jamais versés.
- `POST /api/v1/historical_archives_transfer/propose` `{entity_id, document_ids, parent_unit_id}` : crée le bordereau.
- P30 : proposition automatique de chaque document conservé (un bordereau par jour et par entité).
- Un bordereau intégré marque les documents comme versés ; un bordereau refusé les remet dans la liste.

Requiert 14 Archivage **configuré**. Table propre : `TransferredRecord`.
