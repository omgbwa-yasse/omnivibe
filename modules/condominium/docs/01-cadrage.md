# 100 Syndic de copropriété — Cadrage

## Objectif
Tenir la copropriété : lots, tantièmes, budget, appels de fonds, charges, assemblées et votes.

## Utilisateurs
Syndic, conseil syndical, copropriétaire

## Dépendances
9 Contacts, 17 Ventes, 25 Comptabilité (facultatif). Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Règles de majorité (simple, absolue, double, unanimité) paramétrables par pays ; répartition par tantièmes.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Lot | `Lot` |
| Clé de répartition / tantièmes | `AllocationKey` |
| Appel de fonds | `FundCall` |
| Assemblée générale | `Assembly` |
| Résolution | `Resolution` |

## Sous-domaines couverts
Immeubles et lots ; clés ; budget et appels ; dépenses et régularisation ; AG, résolutions et votes ; travaux.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Convocation électronique avec accusé, vote en ligne.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/condominium/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
