# 61 Agence immobilière — Cadrage

## Objectif
Suivre mandats, annonces, prospects, visites, offres et commissions jusqu'à la vente.

## Utilisateurs
Agent, directeur d'agence, comptable

## Dépendances
9 Contacts, 17 Ventes. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Réglementation des agents immobiliers (carte professionnelle), plafond de commission paramétrable.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Mandat | `Mandate` |
| Annonce | `Listing` |
| Prospect | `Lead` |
| Offre | `Offer` |
| Compromis / vente | `Deal` |

## Sous-domaines couverts
Mandats et expiration ; annonces ; prospects et rapprochement ; visites ; offres et acceptation ; vente, facturation de la commission, partage agents.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Diffusion automatique vers les portails, signature électronique.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/real_estate_agency/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
