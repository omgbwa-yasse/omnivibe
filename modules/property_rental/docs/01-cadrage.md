# 48 Gestion locative — Cadrage (v0.2)

Cadrage du groupe validé le 23/12/2026 : `docs/groupe-immobilier.md`.

## Objectif

Gérer des biens loués pour leur propriétaire ou pour compte propre : baux, appels de loyers et quittances, encaissements rapprochés, relances, charges régularisées, dépôts de garantie restitués avec retenues motivées, relevés de gérance reversés aux propriétaires.

Objectifs mesurables : un impayé est relancé dans les 5 jours ; les charges sont régularisées chaque année ; chaque propriétaire reçoit un relevé mensuel ; le délai de restitution des dépôts est suivi.

| # | Information | Décision |
|---|---|---|
| 1 | Numéro, nom | 48 Gestion locative (`property_rental`) |
| 2 | Type | Vertical |
| 3 | Utilisateurs | Gestionnaire, comptable, technicien, administrateur du module ; propriétaire et locataire en lecture (portail, add-on) |
| 4 | Requiert | 9 Contacts, 17 Ventes (factures des loyers), 76 Contrats (bail signé, facultatif) |
| 5 | Add-ons | `rental_portal` (espace locataire et propriétaire), `rental_mobile_money` (paiement des loyers via 28) |
| 6 | Contraintes | Bail d'habitation ou professionnel ; plafond du dépôt (P04), délai de restitution (P11), plafond de révision (P09) selon le pays : paramètres sans valeur légale livrée |
| 7 | MVP | Patrimoine et équipements, mandats, baux et garanties, états des lieux comparés, appels, encaissements et lettrage, relances, révision, régularisation des charges, dépôt, incidents, relevés de gérance |
| 8 | Hors MVP | Signature électronique du bail, portail, comptabilité du mandant (via 13) |
| 9 | Volumes | 50 à 5 000 lots gérés par entité |

Hypothèses : une entité gère un ou plusieurs portefeuilles ; le dépôt est détenu par le gestionnaire (il n'entre pas dans les relevés) ; les honoraires sont calculés sur l'encaissé, pas sur l'appelé.
