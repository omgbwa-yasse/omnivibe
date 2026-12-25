# Add-on — Codes-barres du stock (`stock_barcode`)

Parent : **Stock** (requiert Articles). Statut : facultatif.

- **Ce qu'il fait** : attribue des codes EAN-13 internes aux articles qui n'en ont pas, imprime les étiquettes, et fait les réceptions, sorties et inventaires en scannant (caméra du téléphone via BarcodeDetector, ou saisie / douchette).
- **Réglages** : P01 `prefix` (200, plage interne GS1).
- **API** : `GET stock_barcode/lookup`, `POST scan`, `POST assign`, `GET labels`.
- **Écrans** : `/stock/scan`, `/stock/labels`.
- **Tests** : `addons/stock_barcode/tests`.
