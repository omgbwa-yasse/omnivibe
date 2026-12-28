# Dictionnaire de données — Fabrication

Généré depuis `models.py`.


## Workcenter — workcenter

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| hourly_cost | DecimalField | non | 0 |  | hourly cost  |
| hours_per_day | DecimalField | non | 8 |  | opening hours per day  |

Contrainte `uniq_mfg_workcenter_code`.

## DowntimeReason — downtime reason

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| planned | BooleanField | non | False |  | planned stop (excluded from availability)  |

Contrainte `uniq_mfg_downtime_reason_code`.

## ScrapReason — scrap reason

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |

Contrainte `uniq_mfg_scrap_reason_code`.

## ControlPoint — control point

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| critical | BooleanField | non | False |  | critical control point (CCP)  |
| limits | CharField | non |  |  | critical limits  |
| blocking | BooleanField | non | True |  | a failed check blocks the end of the order  |

Contrainte `uniq_mfg_control_point_code`.

## Bom — bom

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | CharField | oui |  |  | code  |
| product | ForeignKey | oui |  | omni_products.Product | finished product  |
| version | CharField | non | 1 |  | version  |
| quantity | DecimalField | non | 1 |  | quantity produced  |
| notes | TextField | non |  |  | notes  |
| status | CharField | non | draft |  | statut  |

Contrainte `uniq_mfg_bom_code`.

## BomLine — bom line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bom | ForeignKey | oui |  | omni_manufacturing.Bom | bom  |
| component | ForeignKey | oui |  | omni_products.Product | component  |
| quantity | DecimalField | non | 0 |  | quantité  |
| scrap_rate | DecimalField | non | 0 |  | expected loss %  |
| sub_bom | ForeignKey | non |  | omni_manufacturing.Bom | sub-assembly (its own BOM)  |

## RoutingStep — routing step

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bom | ForeignKey | oui |  | omni_manufacturing.Bom | bom  |
| sequence | PositiveIntegerField | non | 10 |  | sequence  |
| name | CharField | oui |  |  | operation  |
| workcenter | ForeignKey | oui |  | omni_manufacturing.Workcenter | workcenter  |
| minutes | DecimalField | non | 0 |  | minutes for the BOM quantity  |
| setup_minutes | DecimalField | non | 0 |  | setup minutes  |

## ManufacturingOrder — manufacturing order

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | numéro  |
| bom | ForeignKey | oui |  | omni_manufacturing.Bom | bom  |
| quantity | DecimalField | non | 0 |  | quantity to produce  |
| planned_start | DateField | non |  |  | planned start  |
| planned_end | DateField | non |  |  | planned end  |
| origin | CharField | non |  |  | origin (customer order…)  |
| produced_quantity | DecimalField | non | 0 |  | good quantity produced  |
| scrap_quantity | DecimalField | non | 0 |  | scrapped quantity  |
| planned_cost | DecimalField | non | 0 |  | planned cost  |
| material_cost | DecimalField | non | 0 |  | actual material cost  |
| labour_cost | DecimalField | non | 0 |  | actual operations cost  |
| unit_cost | DecimalField | non | 0 |  | actual unit cost price  |
| lot | ForeignKey | non |  | omni_stock.Lot | lot  |
| done_on | DateField | non |  |  | finished on  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## OrderComponent — order component

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_manufacturing.ManufacturingOrder | order  |
| component | ForeignKey | oui |  | omni_products.Product | component  |
| planned_quantity | DecimalField | non | 0 |  | planned quantity  |
| consumed_quantity | DecimalField | non | 0 |  | consumed quantity  |
| lot | ForeignKey | non |  | omni_stock.Lot | lot consumed (traceability)  |
| unit_cost | DecimalField | non | 0 |  | unit cost  |

## WorkOrder — work order

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_manufacturing.ManufacturingOrder | order  |
| sequence | PositiveIntegerField | non | 10 |  | sequence  |
| name | CharField | oui |  |  | operation  |
| workcenter | ForeignKey | oui |  | omni_manufacturing.Workcenter | workcenter  |
| planned_minutes | DecimalField | non | 0 |  | planned minutes  |
| actual_minutes | DecimalField | non | 0 |  | actual minutes  |
| good_quantity | DecimalField | non | 0 |  | good quantity  |
| scrap_quantity | DecimalField | non | 0 |  | scrapped quantity  |
| operator | CharField | non |  |  | operator  |
| started_at | DateTimeField | non |  |  | started at  |
| finished_at | DateTimeField | non |  |  | finished at  |
| status | CharField | non | pending |  | statut  |

## Downtime — downtime

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workcenter | ForeignKey | oui |  | omni_manufacturing.Workcenter | workcenter  |
| work_order | ForeignKey | non |  | omni_manufacturing.WorkOrder | work order  |
| reason | ForeignKey | oui |  | omni_manufacturing.DowntimeReason | reason  |
| date | DateField | oui |  |  | date  |
| minutes | DecimalField | non | 0 |  | minutes  |
| notes | CharField | non |  |  | notes  |

## ScrapRecord — scrap record

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_manufacturing.ManufacturingOrder | order  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| quantity | DecimalField | non | 0 |  | quantité  |
| reason | ForeignKey | oui |  | omni_manufacturing.ScrapReason | reason  |
| date | DateField | oui |  |  | date  |
| stock_move_id | PositiveBigIntegerField | non |  |  | stock move id  |

## QualityCheck — quality check

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_manufacturing.ManufacturingOrder | order  |
| point | ForeignKey | oui |  | omni_manufacturing.ControlPoint | point  |
| measured | CharField | non |  |  | measured value  |
| result | CharField | non | pass |  | result  |
| corrective_action | TextField | non |  |  | corrective action  |
| date | DateField | oui |  |  | date  |
