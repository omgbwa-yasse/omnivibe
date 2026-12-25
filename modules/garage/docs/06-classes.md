# Dictionnaire de données — Garage

Généré depuis `models.py`.


## Bay — bay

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
| kind | CharField | non | lift |  | type  |

Contrainte `garage_bay_code`.

## LabourRate — labour rate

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
| hourly_rate | DecimalField | non | 0 |  | hourly rate  |

Contrainte `garage_rate_code`.

## Operation — operation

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
| rate | ForeignKey | oui |  | omni_garage.LabourRate | trade rate  |
| standard_hours | DecimalField | non | 1 |  | standard time (h)  |
| warranty_days | PositiveIntegerField | non | 0 |  | warranty (days)  |
| parts | JSONField | non |  |  | usual parts — List of {product_code, quantity} |

Contrainte `garage_operation_code`.

## ServicePlan — service plan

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
| interval_km | PositiveIntegerField | non | 10000 |  | every (km)  |
| interval_months | PositiveIntegerField | non | 12 |  | every (months)  |

Contrainte `garage_plan_code`.

## ServicePlanItem — service plan item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| plan | ForeignKey | oui |  | omni_garage.ServicePlan | plan  |
| operation | ForeignKey | oui |  | omni_garage.Operation | operation  |
| every_n_services | PositiveSmallIntegerField | non | 1 |  | every N services  |

Contrainte `garage_plan_item`.

## InspectionPoint — inspection point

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
| stage | CharField | oui |  |  | stage  |

Contrainte `garage_point_code`.

## Vehicle — vehicle

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | owner  |
| plate | CharField | oui |  |  | registration plate  |
| vin | CharField | non |  |  | VIN (ISO 3779)  |
| make | CharField | oui |  |  | make  |
| model | CharField | non |  |  | model  |
| year | PositiveSmallIntegerField | non |  |  | year  |
| fuel | CharField | non |  |  | fuel  |
| colour | CharField | non |  |  | couleur  |
| engine | CharField | non |  |  | engine  |
| first_registration | DateField | non |  |  | first registration  |
| service_plan | ForeignKey | non |  | omni_garage.ServicePlan | service plan  |
| mileage | PositiveIntegerField | non | 0 |  | mileage (km)  |
| mileage_on | DateField | non |  |  | mileage read on  |
| next_service_km | PositiveIntegerField | non |  |  | next service at (km)  |
| next_service_date | DateField | non |  |  | next service date  |
| notes | TextField | non |  |  | notes  |

Contrainte `garage_vehicle_plate`.

## Booking — booking

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_garage.Vehicle | vehicle  |
| start | DateTimeField | oui |  |  | appointment  |
| hours | DecimalField | non | 1 |  | planned hours  |
| bay | ForeignKey | non |  | omni_garage.Bay | bay  |
| request | TextField | oui |  |  | request  |
| order | ForeignKey | non |  | omni_garage.RepairOrder | order  |
| status | CharField | non | booked |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## RepairOrder — repair order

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
| vehicle | ForeignKey | oui |  | omni_garage.Vehicle | vehicle  |
| date_in | DateField | oui |  |  | received on  |
| mileage_in | PositiveIntegerField | oui |  |  | mileage on arrival  |
| complaint | TextField | oui |  |  | customer complaint  |
| diagnosis | TextField | non |  |  | diagnosis  |
| promised_on | DateField | non |  |  | promised for  |
| advisor | ForeignKey | non |  | auth.User | service advisor  |
| bay | ForeignKey | non |  | omni_garage.Bay | bay  |
| source | CharField | non | walk_in |  | source  |
| source_ref | CharField | non |  |  | référence d'origine — Caller module and record (e.g. vehicle_rental:12) |
| total | DecimalField | non | 0 |  | total excl. tax  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| approved_at | DateTimeField | non |  |  | approved at  |
| delivered_at | DateTimeField | non |  |  | delivered at  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `garage_order_number`.

## CheckIn — check in

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | OneToOneField | oui |  | omni_garage.RepairOrder | repair order  |
| at | DateTimeField | oui |  |  | checked in at  |
| fuel_eighths | PositiveSmallIntegerField | non | 4 |  | fuel (eighths)  |
| damages | TextField | non |  |  | existing damages  |
| belongings | CharField | non |  |  | belongings left in the vehicle  |
| points | JSONField | non |  |  | points checked — {point_code: ok | note} |
| signed_by | CharField | non |  |  | signed by  |
| signed_at | DateTimeField | non |  |  | signed at  |

## Quote — quote

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| version | PositiveSmallIntegerField | oui |  |  | version  |
| total | DecimalField | non | 0 |  | total excl. tax  |
| lines | JSONField | non |  |  | quoted lines  |
| valid_until | DateField | oui |  |  | valable jusqu'au  |
| accepted_by | CharField | non |  |  | accepted by  |
| decided_at | DateTimeField | non |  |  | decided at  |
| status | CharField | non | sent |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `garage_quote_version`.

## Job — job

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| operation | ForeignKey | non |  | omni_garage.Operation | operation  |
| description | CharField | oui |  |  | description  |
| rate | ForeignKey | non |  | omni_garage.LabourRate | trade rate  |
| standard_hours | DecimalField | non | 1 |  | billed time (h)  |
| technician | ForeignKey | non |  | auth.User | technician  |
| bay | ForeignKey | non |  | omni_garage.Bay | bay  |
| worked_hours | DecimalField | non | 0 |  | clocked time (h)  |
| status | CharField | non | todo |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## TimeEntry — time entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| job | ForeignKey | oui |  | omni_garage.Job | job  |
| technician | ForeignKey | oui |  | auth.User | technician  |
| started_at | DateTimeField | oui |  |  | started at  |
| ended_at | DateTimeField | non |  |  | ended at  |
| hours | DecimalField | non | 0 |  | hours  |

Contrainte `garage_one_running_clock`.

## RepairLine — repair line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| kind | CharField | oui |  |  | type  |
| job | ForeignKey | non |  | omni_garage.Job | job  |
| product | ForeignKey | non |  | omni_products.Product | part  |
| description | CharField | oui |  |  | description  |
| quantity | DecimalField | non | 1 |  | quantity / hours  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| technician | ForeignKey | non |  | auth.User | technician  |
| warranty_days | PositiveIntegerField | non | 0 |  | warranty (days)  |
| under_warranty | BooleanField | non | False |  | covered by a warranty  |
| stock_move_id | PositiveBigIntegerField | non |  |  | stock move id  |

Contrainte `garage_part_has_product`.

## PartRequest — part request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| product | ForeignKey | oui |  | omni_products.Product | part  |
| quantity | DecimalField | non | 1 |  | quantité  |
| supplier | ForeignKey | non |  | omni_contacts.Contact | supplier  |
| expected_on | DateField | non |  |  | expected on  |
| purchase_order_id | PositiveBigIntegerField | non |  |  | purchase order id  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Sublet — sublet

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| supplier | ForeignKey | oui |  | omni_contacts.Contact | subcontractor  |
| description | CharField | oui |  |  | description  |
| cost | DecimalField | non | 0 |  | cost  |
| price | DecimalField | non | 0 |  | price to the customer  |
| line | ForeignKey | non |  | omni_garage.RepairLine | line  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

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
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| checked_by | ForeignKey | oui |  | auth.User | checked by  |
| at | DateTimeField | oui |  |  | checked at  |
| road_test_km | PositiveIntegerField | non | 0 |  | road test (km)  |
| points | JSONField | non |  |  | points checked  |
| result | CharField | oui |  |  | result  |
| notes | TextField | non |  |  | notes  |

## Warranty — warranty

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_garage.Vehicle | vehicle  |
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| line | ForeignKey | oui |  | omni_garage.RepairLine | line  |
| description | CharField | oui |  |  | description  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | until  |
| km_limit | PositiveIntegerField | non |  |  | up to (km)  |

## WarrantyClaim — warranty claim

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| warranty | ForeignKey | oui |  | omni_garage.Warranty | warranty  |
| date | DateField | oui |  |  | claimed on  |
| mileage | PositiveIntegerField | oui |  |  | mileage  |
| description | TextField | oui |  |  | problem  |
| order | ForeignKey | non |  | omni_garage.RepairOrder | repair order  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## ServiceReminder — service reminder

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_garage.Vehicle | vehicle  |
| due_date | DateField | non |  |  | échéance  |
| due_km | PositiveIntegerField | non |  |  | due at (km)  |
| reason | CharField | oui |  |  | motif  |
| sent_at | DateTimeField | non |  |  | sent at  |
| status | CharField | non | pending |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## RecallCampaign — recall campaign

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
| make | CharField | oui |  |  | make  |
| model | CharField | non |  |  | model  |
| year_from | PositiveSmallIntegerField | non |  |  | from year  |
| year_to | PositiveSmallIntegerField | non |  |  | to year  |
| vin_prefix | CharField | non |  |  | VIN prefix  |
| operation | ForeignKey | non |  | omni_garage.Operation | operation  |
| reference | CharField | non |  |  | manufacturer reference  |
| ends_on | DateField | non |  |  | ends on  |

Contrainte `garage_recall_code`.

## RecallMatch — recall match

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| campaign | ForeignKey | oui |  | omni_garage.RecallCampaign | campaign  |
| vehicle | ForeignKey | oui |  | omni_garage.Vehicle | vehicle  |
| order | ForeignKey | non |  | omni_garage.RepairOrder | order  |
| status | CharField | non | open |  | statut  |

Contrainte `garage_recall_match`.

## CourtesyVehicle — courtesy vehicle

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
| plate | CharField | oui |  |  | registration plate  |
| make | CharField | non |  |  | make  |
| mileage | PositiveIntegerField | non | 0 |  | mileage (km)  |

Contrainte `garage_courtesy_code`.

## CourtesyLoan — courtesy loan

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_garage.RepairOrder | repair order  |
| vehicle | ForeignKey | oui |  | omni_garage.CourtesyVehicle | courtesy vehicle  |
| driver_licence | CharField | oui |  |  | driving licence  |
| out_at | DateTimeField | oui |  |  | out at  |
| mileage_out | PositiveIntegerField | oui |  |  | mileage out  |
| fuel_out | PositiveSmallIntegerField | non | 8 |  | fuel out (eighths)  |
| back_at | DateTimeField | non |  |  | back at  |
| mileage_back | PositiveIntegerField | non |  |  | mileage back  |
| fuel_back | PositiveSmallIntegerField | non |  |  | fuel back (eighths)  |
| damages | TextField | non |  |  | damages at return  |
| status | CharField | non | out |  | statut  |

Contrainte `garage_courtesy_one_loan`.
