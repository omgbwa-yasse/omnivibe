# 48 Gestion locative — Configuration (v0.2)

## Paramètres

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | `numbering.lease_pattern` | `BAIL-{YYYY}-{SEQ:4}` | Numéro des baux (verrouillé après usage) |
| P02 | `numbering.receipt_pattern` | `QUIT-{YYYY}-{SEQ:5}` | Quittances, sans trou |
| P03 | `invoice.enabled` | oui | Facturer les appels dans le module 17 |
| P04 | `deposit.max_months` | 3 | Plafond du dépôt en mois de loyer |
| P05 | `inspection.required` | oui | État des lieux d'entrée signé avant activation |
| P06 | `invoice.rent_tax_rate` | 0 | Taxe sur les loyers (%) |
| P07 | `reminder.days_after_due` | 5 | Conservé de la v0.1 ; les délais sont désormais portés par les niveaux de relance |
| P08 | `guarantee.required` | non | Garantie obligatoire (bail d'habitation) |
| P09 | `revision.cap_percent` | 0 | Plafond de la révision (0 = aucun) |
| P10 | `deposit.call_on_activation` | non | Appeler le dépôt à l'activation |
| P11 | `deposit.refund_days` | 30 | Délai de restitution, alerte après |
| P12 | `deposit.motivated_deductions` | oui | Motif obligatoire pour une retenue |
| P13 | `charges.building_key` | `surface` | Répartition des charges de l'immeuble |
| P14 | `numbering.mandate_pattern` | `MG-{YYYY}-{SEQ:4}` | Mandats (verrouillé après usage) |
| P15 | `numbering.payment_pattern` | `ENC-{YYYY}-{SEQ:5}` | Encaissements, sans trou |
| P16 | `numbering.statement_pattern` | `RG-{YYYY}-{SEQ:5}` | Relevés de gérance, sans trou |

## Listes de valeurs livrées

- Types de biens : appartement, studio, chambre, maison, local commercial, bureau, entrepôt, immeuble, terrain.
- Types de charges : eau, électricité des parties communes, gardiennage, entretien, ordures, ascenseur (récupérables) ; assurance, impôt foncier, grosses réparations (non récupérables).
- Niveaux de relance : R1 rappel amiable (5 j), R2 relance ferme (15 j), R3 mise en demeure (30 j), sans frais.
- Indice : « Indice national des loyers », valeurs à saisir.

## Contrôles

| Code | Contrôle | Bloquant |
|---|---|---|
| C01 | Au moins un bien | Oui |
| C02 | Au moins un niveau de relance actif | Non |
| C03 | Valeurs connues pour chaque indice utilisé par un bail | Non |
