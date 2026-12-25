# 85 Mines et carrières — Cadrage

## Objectif
Exploiter sous titre valide, tenir le registre des explosifs, peser et vendre, déclarer les redevances.

## Utilisateurs
Chef de site, boutefeu, peseur, responsable environnement

## Dépendances
9 Contacts, 17 Ventes. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Code minier (titres, redevances ad valorem ou à la tonne), réglementation des explosifs (registre), charge à l'essieu CEMAC, seuils environnementaux.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Titre | `Title` |
| Site | `Site` |
| Registre des explosifs | `MagazineEntry` |
| Tir | `Blast` |
| Ticket de pesée | `Ticket` |
| Redevance | `royalty` |

## Sous-domaines couverts
Titres et sites ; explosifs et tirs ; production ; pesage et ventes ; redevances et réhabilitation ; environnement.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Maintenance des engins (35), sécurité (module ohs), qualité (38).

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/mining/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
