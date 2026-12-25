# Dictionnaire de données — Entrepôt pour tiers (WMS)

Généré depuis `models.py`.


## Zone — zone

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
| warehouse | ForeignKey | oui |  | omni_stock.Warehouse | warehouse  |
| kind | CharField | non | ambient |  | storage condition  |
| area_m2 | DecimalField | non | 0 |  | area m²  |

Contrainte `uniq_wms_zone_code`.

## LocationType — location type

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
| capacity_pallets | PositiveSmallIntegerField | non | 1 |  | capacity (pallets)  |
| max_weight_kg | DecimalField | non | 0 |  | max weight kg  |
| is_dock | BooleanField | non | False |  | receiving / shipping dock  |
| is_pick_face | BooleanField | non | False |  | picking face  |

Contrainte `uniq_wms_locationtype_code`.

## DiscrepancyReason — discrepancy reason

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

Contrainte `uniq_wms_discrepancyreason_code`.

## Location — location

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| warehouse | ForeignKey | oui |  | omni_stock.Warehouse | warehouse  |
| zone | ForeignKey | non |  | omni_warehousing.Zone | zone  |
| type | ForeignKey | non |  | omni_warehousing.LocationType | location type  |
| code | CharField | oui |  |  | code (aisle-rack-level-bin)  |
| aisle | CharField | non |  |  | aisle  |
| rack | CharField | non |  |  | rack  |
| level | CharField | non |  |  | level  |
| kind | CharField | non | pallet |  | type  |
| capacity_pallets | PositiveSmallIntegerField | non | 1 |  | capacity (pallets)  |
| max_weight_kg | DecimalField | non | 0 |  | max weight kg  |
| blocked | BooleanField | non | False |  | blocked  |
| last_counted_on | DateField | non |  |  | last counted on  |

Contrainte `wms_location_code`.

## StorageAgreement — storage agreement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| reference | CharField | non |  |  | contract reference  |
| start_date | DateField | non |  |  | start date  |
| end_date | DateField | non |  |  | end date  |
| pallet_day_rate | DecimalField | non | 0 |  | storage per pallet per day  |
| handling_in_rate | DecimalField | non | 0 |  | handling in per unit  |
| handling_out_rate | DecimalField | non | 0 |  | handling out per unit  |
| minimum_monthly | DecimalField | non | 0 |  | minimum monthly billing  |
| liability_limit | DecimalField | non | 0 |  | liability limit per kg  |
| billed_until | DateField | non |  |  | billed until  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## TariffLine — tariff line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | ForeignKey | oui |  | omni_warehousing.StorageAgreement | agreement  |
| kind | CharField | non | service |  | type  |
| label | CharField | oui |  |  | libellé  |
| rate | DecimalField | non | 0 |  | taux  |
| quantity | DecimalField | non | 0 |  | quantity (m² for an area)  |

## Item — item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| sku | CharField | oui |  |  | client SKU  |
| description | CharField | oui |  |  | description  |
| barcode | CharField | non |  |  | barcode (GTIN)  |
| units_per_pallet | PositiveIntegerField | non | 1 |  | units per pallet  |
| units_per_carton | PositiveIntegerField | non | 1 |  | units per carton  |
| unit_weight_kg | DecimalField | non | 0 |  | unit weight kg  |
| storage_condition | CharField | non | ambient |  | storage condition  |
| tracks_expiry | BooleanField | non | False |  | expiry tracked (FEFO)  |
| min_shelf_life_days | PositiveIntegerField | non | 0 |  | minimum remaining shelf life at receipt (days)  |

Contrainte `wms_item_sku`.

## Receipt — receipt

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
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| asn_reference | CharField | non |  |  | client ASN reference  |
| expected_on | DateField | oui |  |  | expected on  |
| arrived_at | DateTimeField | non |  |  | arrived at  |
| received_on | DateField | non |  |  | received on  |
| dock | ForeignKey | non |  | omni_warehousing.Location | dock  |
| carrier_reference | CharField | non |  |  | carrier reference  |
| truck_plate | CharField | non |  |  | truck  |
| seal | CharField | non |  |  | seal  |
| status | CharField | non | expected |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## ReceiptLine — receipt line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| receipt | ForeignKey | oui |  | omni_warehousing.Receipt | receipt  |
| item | ForeignKey | oui |  | omni_warehousing.Item | item  |
| expected_quantity | DecimalField | oui |  |  | expected  |
| received_quantity | DecimalField | non | 0 |  | received  |
| damaged_quantity | DecimalField | non | 0 |  | damaged  |
| lot | CharField | non |  |  | lot  |
| expiry_date | DateField | non |  |  | expiry  |
| sscc | CharField | non |  |  | SSCC  |
| location | ForeignKey | non |  | omni_warehousing.Location | location  |

## Discrepancy — discrepancy

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| receipt | ForeignKey | oui |  | omni_warehousing.Receipt | receipt  |
| line | ForeignKey | non |  | omni_warehousing.ReceiptLine | line  |
| kind | CharField | oui |  |  | type  |
| quantity | DecimalField | oui |  |  | quantité  |
| reason | ForeignKey | non |  | omni_warehousing.DiscrepancyReason | reason  |
| note | CharField | non |  |  | note  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## StockUnit — stock unit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| item | ForeignKey | oui |  | omni_warehousing.Item | item  |
| location | ForeignKey | oui |  | omni_warehousing.Location | location  |
| lot | CharField | non |  |  | lot  |
| expiry_date | DateField | non |  |  | expiry  |
| sscc | CharField | non |  |  | SSCC  |
| received_on | DateField | oui |  |  | received on  |
| quantity | DecimalField | oui |  |  | quantité  |
| reserved | DecimalField | non | 0 |  | reserved  |
| hold | CharField | non | available |  | hold  |
| hold_reason | CharField | non |  |  | hold reason  |

Contrainte `wms_unit_non_negative`.

Contrainte `wms_unit_reserved_le_qty`.

## PutawayTask — putaway task

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| unit | ForeignKey | oui |  | omni_warehousing.StockUnit | unit  |
| receipt | ForeignKey | non |  | omni_warehousing.Receipt | receipt  |
| suggested | ForeignKey | non |  | omni_warehousing.Location | suggested location  |
| location | ForeignKey | non |  | omni_warehousing.Location | location used  |
| done_at | DateTimeField | non |  |  | done at  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Movement — movement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| kind | CharField | oui |  |  | type  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| item | ForeignKey | oui |  | omni_warehousing.Item | item  |
| quantity | DecimalField | oui |  |  | quantité  |
| date | DateField | oui |  |  | date  |
| from_location | ForeignKey | non |  | omni_warehousing.Location | from location  |
| to_location | ForeignKey | non |  | omni_warehousing.Location | to location  |
| lot | CharField | non |  |  | lot  |
| reference | CharField | non |  |  | référence  |

## Wave — wave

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
| planned_on | DateField | oui |  |  | planned on  |
| carrier | CharField | non |  |  | carrier / route  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Order — order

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
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| client_reference | CharField | non |  |  | client order reference  |
| wave | ForeignKey | non |  | omni_warehousing.Wave | wave  |
| consignee | CharField | oui |  |  | consignee  |
| address | CharField | non |  |  | delivery address  |
| requested_on | DateField | non |  |  | requested on  |
| priority | PositiveSmallIntegerField | non | 5 |  | priorité  |
| min_shelf_life_days | PositiveIntegerField | non | 0 |  | minimum remaining shelf life at shipping (days)  |
| carrier | CharField | non |  |  | carrier  |
| tracking_number | CharField | non |  |  | tracking number  |
| shipped_on | DateField | non |  |  | shipped on  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## OrderLine — order line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_warehousing.Order | order  |
| item | ForeignKey | oui |  | omni_warehousing.Item | item  |
| quantity | DecimalField | oui |  |  | quantité  |
| lot | CharField | non |  |  | requested lot  |
| picked_quantity | DecimalField | non | 0 |  | picked  |

## PickTask — pick task

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_warehousing.Order | order  |
| line | ForeignKey | oui |  | omni_warehousing.OrderLine | line  |
| unit | ForeignKey | oui |  | omni_warehousing.StockUnit | unit  |
| location | ForeignKey | oui |  | omni_warehousing.Location | location  |
| quantity | DecimalField | oui |  |  | quantité  |
| picked_quantity | DecimalField | non | 0 |  | picked  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Parcel — parcel

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_warehousing.Order | order  |
| kind | CharField | non | carton |  | type  |
| sscc | CharField | non |  |  | SSCC  |
| weight_kg | DecimalField | non | 0 |  | weight kg  |
| contents | CharField | non |  |  | contents  |

## CycleCount — cycle count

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
| zone | ForeignKey | non |  | omni_warehousing.Zone | zone  |
| planned_on | DateField | oui |  |  | planned on  |
| blind | BooleanField | non | True |  | blind count (expected quantity hidden)  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## CountLine — count line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| count | ForeignKey | oui |  | omni_warehousing.CycleCount | count  |
| unit | ForeignKey | non |  | omni_warehousing.StockUnit | unit  |
| location | ForeignKey | oui |  | omni_warehousing.Location | location  |
| item | ForeignKey | oui |  | omni_warehousing.Item | item  |
| lot | CharField | non |  |  | lot  |
| expected_quantity | DecimalField | non | 0 |  | expected  |
| counted_quantity | DecimalField | non |  |  | compté  |
| reason | ForeignKey | non |  | omni_warehousing.DiscrepancyReason | reason  |

## ValueAddedService — value added service

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | ForeignKey | oui |  | omni_warehousing.StorageAgreement | agreement  |
| tariff | ForeignKey | oui |  | omni_warehousing.TariffLine | tariff  |
| date | DateField | oui |  |  | date  |
| quantity | DecimalField | oui |  |  | quantité  |
| order | ForeignKey | non |  | omni_warehousing.Order | order  |
| receipt | ForeignKey | non |  | omni_warehousing.Receipt | receipt  |
| note | CharField | non |  |  | note  |

## BillingStatement — billing statement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | ForeignKey | oui |  | omni_warehousing.StorageAgreement | agreement  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | vers  |
| pallet_days | PositiveIntegerField | non | 0 |  | pallet-days  |
| units_in | DecimalField | non | 0 |  | units in  |
| units_out | DecimalField | non | 0 |  | units out  |
| orders | PositiveIntegerField | non | 0 |  | orders shipped  |
| pick_lines | PositiveIntegerField | non | 0 |  | lines picked  |
| storage_amount | DecimalField | non | 0 |  | storage  |
| handling_amount | DecimalField | non | 0 |  | handling  |
| services_amount | DecimalField | non | 0 |  | other services  |
| minimum_adjustment | DecimalField | non | 0 |  | minimum adjustment  |
| total | DecimalField | non | 0 |  | total  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
