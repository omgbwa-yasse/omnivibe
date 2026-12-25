# 82 Exploitation agricole — Cadrage

## Objectif
Conduire les cultures de la parcelle à la vente du lot, avec traçabilité des intrants et marges.

## Utilisateurs
Chef d'exploitation, chef de culture, magasinier

## Dépendances
9 Contacts, 17 Ventes, 19 Stock. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Traçabilité type GlobalG.A.P. (parcelle → lot → acheteur), délais avant récolte des produits phytosanitaires, cahier des charges bio.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Parcelle | `Plot` |
| Campagne | `Season` |
| Cycle cultural | `CropCycle` |
| Intervention | `Operation` |
| Intrant | `InputUse` |
| Lot de récolte | `HarvestLot` |

## Sous-domaines couverts
Parcelles ; campagnes et rotation ; interventions et intrants ; récoltes et lots ; ventes ; coûts et marges.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Maintenance des engins (35), contrôle qualité (38).

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/farming/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
