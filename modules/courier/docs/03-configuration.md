# 93 Coursier — Configuration (v0.2)

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | numbering.order_pattern | CRS-{YYYY}{MM}-{SEQ:6} | Numéro des courses |
| P02 | price.base | 500 | Prise en charge |
| P03 | price.per_km | 150 | Prix par km |
| P04 | price.road_factor | 1,3 | Coefficient route / vol d'oiseau |
| P05 | assignment.radius_km | 5 | Rayon de recherche |
| P06 | courier.max_parallel | 2 | Courses simultanées |
| P07 | delivery.code_required | Oui | Code du destinataire |
| P08 | failed.fee_rate | 50 % | Prix d'un échec |
| P09 | price.minimum | 1 000 | Prix minimal |
| P10 | cod.method | cash | Moyen de paiement (28) |
| P11 | weight.included_kg | 5 | Poids compris |
| P12 | weight.per_kg | 100 | Supplément par kg |
| P13 | cash.limit | 100 000 | Plafond d'espèces (0 = aucun) |
| P14 | remit.tolerance | 0 | Écart toléré à la remise |
| P15 | pay.per_delivery | 300 | Rémunération par livraison |
| P16 | merchant.cod_fee_rate | 1,5 % | Frais d'encaissement |
| P17 | privacy.anonymize_days | 180 | Effacement des destinataires |
| P18 | numbering.route_pattern | TRN-{YYYY}{MM}-{SEQ:4} | Numéro des tournées |
| P19 | documents.licence_required | Oui | Permis des motorisés |

Listes livrées : niveaux de service (standard, express, rendez-vous), types d'incident (6).

| Contrôle | Objet | Bloquant |
|---|---|---|
| C01 | Au moins un livreur | Oui |
| C02 | Au moins un niveau de service actif | Oui |
| C03 | Zones dessinées | Non |
