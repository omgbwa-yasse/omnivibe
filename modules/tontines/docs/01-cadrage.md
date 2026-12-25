# 99 Tontines — Cadrage

## Objectif
Gérer des tontines (ordre fixe, tirage, enchères), leurs séances, cotisations, pénalités et caisse.

## Utilisateurs
Président, trésorier, censeur, membre

## Dépendances
9 Contacts. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Usages des tontines d'Afrique centrale (njangi) : mains multiples, enchères, avaliste, caisse de solidarité.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Tontine | `Tontine` |
| Main | `hands` |
| Séance | `Session` |
| Cotisation | `Contribution` |
| Enchère | `Bid` |
| Caisse | `FundMovement` |

## Sous-domaines couverts
Constitution et calendrier ; séances et cotisations ; désignation du bénéficiaire ; caisse, prêts et aides ; relevés.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Paiement mobile des cotisations (via 28).

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/tontines/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
