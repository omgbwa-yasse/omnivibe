# 128 SST — Étape 3 : configuration

## Paramètres

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | `numbering.incident_pattern` | `INC-{YYYY}-{SEQ:4}` | Numéro d'incident (sans trou, verrouillé après usage) |
| P02 | `numbering.permit_pattern` | `PT-{YYYY}-{SEQ:4}` | Numéro de permis |
| P03 | `numbering.inspection_pattern` | `INS-{YYYY}-{SEQ:4}` | Numéro d'inspection |
| P04 | `declaration.delay_hours` | 72 | RG06 — **à confirmer pour le pays** |
| P05 | `declaration.delay_confirmed` | non | C05 |
| P06 | `risk.review_months` | 12 | RG03 |
| P07 | `risk.high_threshold` | 9 | RG04 |
| P08 | `ppe.notice_days` | 30 | N05 |
| P09 | `kpi.monthly_hours` | 173,33 | Heures par salarié et par mois pour TF/TG |
| P10 | `permit.max_hours` | 12 | RG16 |
| P11 | `permit.check_qualifications` | oui | RG18 |
| P12 | `actions.default_days` | 30 | RG12 |
| P13 | `incident.self_report` | oui | F04 : tout titulaire de ohs.declare déclare |

## Listes livrées (`defaults.py`, idempotent)

- 8 catégories de danger (physique, chimique, biologique, ergonomique, psychosociale, électrique, incendie, routier).
- 8 EPI avec norme, tailles et durée de renouvellement.
- 2 grilles d'inspection (générale, atelier).
- 4 types de permis : point chaud, hauteur (HAUTEUR), espace confiné (SST), électrique (ELEC).

## Contrôles

| Code | Contrôle | Bloquant |
|---|---|---|
| C01 | Au moins un site actif | Oui |
| C02 | Gabarits de numérotation valides | Oui |
| C03 | Le poste de responsable HSE est attribué | Oui |
| C04 | Chaque site actif a au moins un risque évalué | Non |
| C05 | Délai de déclaration confirmé | Non |
