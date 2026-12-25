# 92 Entrepôt pour tiers — Configuration (v0.2)

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | numbering.receipt_pattern | REC-{YYYY}-{SEQ:5} | Numéro des réceptions |
| P02 | numbering.order_pattern | EXP-{YYYY}-{SEQ:5} | Numéro des commandes |
| P03 | numbering.wave_pattern | VAG-{YYYY}-{SEQ:5} | Numéro des vagues |
| P04 | numbering.count_pattern | INV-{YYYY}-{SEQ:4} | Numéro des inventaires |
| P05 | receipt.min_shelf_life_days | 0 | Durée de vie minimale à la réception (RG09) |
| P06 | receipt.tolerance_pct | 0 | Tolérance d'écart (RG09) |
| P07 | gs1.company_prefix | vide | Préfixe GS1 pour les SSCC (RG08) |
| P08 | count.cycle_days | 90 | Fréquence de comptage (RG12) |
| P09 | count.tolerance_pct | 2 | Écart toléré sans motif (RG12) |
| P10 | ship.require_parcels | Non | Colis obligatoires (RG15) |
| P11 | expiry.alert_days | 30 | Alerte de péremption (N01) |

Listes livrées : types d'emplacement (rack, étagère, sol, quai), motifs d'écart (6). Zones : à créer par entrepôt.

| Contrôle | Objet | Bloquant |
|---|---|---|
| C01 | Au moins un emplacement de stockage ouvert | Oui |
| C02 | Un quai pour le rangement guidé | Non |
| C03 | Préfixe GS1 renseigné | Non |
