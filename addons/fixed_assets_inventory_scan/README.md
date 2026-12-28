# Add-on `fixed_assets_inventory_scan`

Parent : **fixed_assets**. Statut : facultatif.

inventaire physique des immobilisations par code-barres ou RFID : campagnes, scans, manquants, déplacés, inconnus.

- Écran : `/apps/fixed_assets_inventory_scan` (écran générique du kit sectoriel).
- API : `/api/v1/fixed_assets_inventory_scan/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `fixed_assets_inventory_scan.view`, `fixed_assets_inventory_scan.manage`, `fixed_assets_inventory_scan.operate`.
- Tests : `addons/fixed_assets_inventory_scan/tests`.
