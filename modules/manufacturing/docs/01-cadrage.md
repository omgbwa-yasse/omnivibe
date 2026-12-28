# 144 Fabrication — Cadrage

## Objectif
Planifier et suivre la production industrielle ou artisanale : nomenclatures, gammes, ordres de fabrication,
consommation des composants, coût de revient réel, rebuts, arrêts, TRS et traçabilité des lots.

## Utilisateurs
Responsable de production, planificateur, opérateur, responsable qualité.

## Dépendances
120 Produits, 19 Stock (consommations et entrées de produits finis par `stock_move`).

## Normes et cadre
HACCP (points critiques de contrôle, limites, actions correctives), TRS / OEE (disponibilité × performance × qualité),
traçabilité amont-aval des lots (règlement CE 178/2002 pour l'agroalimentaire, à titre de référence).

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Nomenclature | `Bom` / `BomLine` |
| Gamme opératoire | `RoutingStep` |
| Poste de travail | `Workcenter` |
| Ordre de fabrication (OF) | `ManufacturingOrder` |
| Opération | `WorkOrder` |
| Rebut | `ScrapRecord` |
| Arrêt | `Downtime` |
| Point de contrôle (CCP) | `ControlPoint` / `QualityCheck` |

## Hors périmètre
Calcul des besoins nets (MRP) multi-niveaux automatique, ordonnancement à capacité finie, sous-traitance d'opérations.
