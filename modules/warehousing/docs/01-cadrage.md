# 92 Entrepôt pour tiers (WMS) — Cadrage

## Objectif
Stocker pour des clients : réceptions, emplacements, FEFO/FIFO, préparations, facturation palette-jour.

## Utilisateurs
Chef d'entrepôt, cariste, client (lecture)

## Dépendances
9 Contacts, 17 Ventes. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Règles FEFO / FIFO, isolement strict des stocks par client.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Contrat de stockage | `StorageAgreement` |
| Emplacement | `Location` |
| Unité de stock | `StockUnit` |
| Réception | `Receipt` |
| Commande de sortie | `Order` |

## Sous-domaines couverts
Contrats ; emplacements et capacité ; réceptions ; mouvements ; préparations ; facturation.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Terminaux RF, EDI client.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/warehousing/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
