# 62 BTP — Cadrage

## Objectif
Chiffrer, exécuter et facturer des chantiers avec situations de travaux, retenue de garantie et sous-traitance.

## Utilisateurs
Conducteur de travaux, métreur, comptable, chef de chantier

## Dépendances
9 Contacts, 13 Projets, 17 Ventes, 18 Achats, 19 Stock. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Pratiques des marchés de travaux (avance de démarrage, retenue de garantie 5 %, situations mensuelles), Acte uniforme OHADA.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Devis / DQE | `Estimate` |
| Situation de travaux | `ProgressStatement` |
| Retenue de garantie | `retention` |
| Sous-traité | `Subcontract` |
| Journal de chantier | `SiteDiary` |

## Sous-domaines couverts
Bibliothèque d'ouvrages ; devis ; chantier ; situations et avances ; sous-traitance ; journal ; consommation de matériaux ; marge.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Planning détaillé (78 Planning), métré BIM.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/construction/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
