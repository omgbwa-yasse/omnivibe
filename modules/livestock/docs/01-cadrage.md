# 83 Élevage — Cadrage

## Objectif
Suivre animaux et bandes : santé, reproduction, alimentation, performances et ventes.

## Utilisateurs
Éleveur, vacher, vétérinaire

## Dépendances
9 Contacts, 17 Ventes, 19 Stock. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Registre d'élevage (traitements, délais d'attente viande / lait / œufs), identification individuelle.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Animal | `Animal` |
| Bande | `Batch` |
| Pesée | `Weighing` |
| Traitement | `Treatment` |
| Reproduction | `Breeding` |
| Mortalité | `Mortality` |

## Sous-domaines couverts
Animaux et filiation ; bandes ; pesées ; registre sanitaire ; reproduction ; alimentation ; ventes ; indicateurs (GMQ, IC).

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Lait (contrôle laitier), abattoir.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/livestock/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
