# 84 Pêche et aquaculture — Cadrage

## Objectif
Piloter les bassins (biomasse, aliment, eau) et la pêche de capture (licences, journal, quotas, premières ventes).

## Utilisateurs
Pisciculteur, patron de pêche, agent des pêches

## Dépendances
9 Contacts, 17 Ventes, 19 Stock. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Codes espèces FAO ASFIS, journal de pêche, repos biologique, quotas, tailles minimales.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Bassin / cage | `Unit` |
| Lot d'élevage | `Stocking` |
| Navire | `Vessel` |
| Licence | `Licence` |
| Marée | `Trip` |
| Capture | `Catch` |

## Sous-domaines couverts
Bassins et lots ; échantillonnages ; alimentation ; qualité de l'eau ; navires et licences ; marées et captures ; ventes ; statistiques.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
VMS (positions des navires), criée électronique.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/fishery/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
