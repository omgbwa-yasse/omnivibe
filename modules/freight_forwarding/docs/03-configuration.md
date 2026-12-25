# 65 Transit / logistique — Configuration (v0.2)

## Paramètres

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | numbering.shipment_pattern | TR-{YYYY}-{SEQ:5} | Numéro des dossiers |
| P02 | demurrage.daily_rate_20 | 15 000 | Surestaries 20' sans tarif de compagnie (RG04) |
| P03 | demurrage.daily_rate_40 | 30 000 | Surestaries 40' sans tarif de compagnie (RG04) |
| P04 | service.tax_rate | 19,25 % | Taxe des prestations (RG05) |
| P05 | numbering.quotation_pattern | COT-{YYYY}-{SEQ:5} | Numéro des cotations |
| P06 | quote.validity_days | 30 | Validité des cotations (RG10) |
| P07 | advance.required | Non | Droits payés seulement si la provision suffit (RG13) |
| P08 | demurrage.alert_days | 2 | Alerte avant fin de franchise (RG17) |
| P09 | claim.notice_days | 3 | Délai de réserve au transporteur (RG16) |
| P10 | weight.air_factor | 167 | kg par m³ en aérien (RG08) |
| P11 | weight.road_factor | 333 | kg par m³ en routier (RG08) |

## Listes de valeurs livrées

Incoterms 2020 (11), types de documents (9), régimes IM4, IM7, EX1, T1 avec leurs documents, lieux (Douala, Kribi, aéroport de Douala, Shanghai, Le Havre). Compagnies, franchises, terminaux et tarif SH sont saisis par le client (la démo en fournit des exemples sans valeur légale).

## Contrôles « module configuré »

| Code | Contrôle | Bloquant |
|---|---|---|
| C01 | Les 11 Incoterms sont présents | Oui |
| C02 | Au moins un régime avec ses documents | Oui |
| C03 | Au moins un terminal avec son tarif de magasinage | Non |
