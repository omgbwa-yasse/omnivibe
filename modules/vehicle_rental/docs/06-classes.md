# Dictionnaire de données — Location de véhicules

Généré depuis `models.py`.


## Branch — branch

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
| address | CharField | non |  |  | adresse  |
| phone | CharField | non |  |  | téléphone  |
| opening_hours | CharField | non |  |  | opening hours  |

Contrainte `uniq_vr_branch_code`.

## BranchRoute — branch route

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| origin | ForeignKey | oui |  | omni_vehicle_rental.Branch | origin  |
| destination | ForeignKey | oui |  | omni_vehicle_rental.Branch | destination  |
| fee | DecimalField | non | 0 |  | one-way fee  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `vr_route_once`.

Contrainte `vr_route_distinct`.

## Category — category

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
| acriss | CharField | non |  |  | ACRISS code — e.g. ECMR, IFAR |
| seats | PositiveSmallIntegerField | non | 5 |  | seats  |
| transmission | CharField | non | manual |  | transmission  |
| daily_rate | DecimalField | non | 0 |  | daily rate  |
| km_per_day | PositiveIntegerField | non | 200 |  | km included per day  |
| extra_km_rate | DecimalField | non | 0 |  | price per extra km  |
| deposit | DecimalField | non | 0 |  | deposit  |
| excess | DecimalField | non | 0 |  | excess (franchise)  |
| min_driver_age | PositiveSmallIntegerField | non | 21 |  | minimum driver age  |
| min_licence_years | PositiveSmallIntegerField | non |  |  | minimum years of licence  |

Contrainte `uniq_vr_category_code`.

## Season — season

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
| starts_on | DateField | oui |  |  | starts on  |
| ends_on | DateField | oui |  |  | ends on  |
| multiplier | DecimalField | non | 100 |  | rate multiplier (%)  |

Contrainte `uniq_vr_season_code`.

Contrainte `vr_season_dates`.

## DurationBand — duration band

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
| min_days | PositiveSmallIntegerField | oui |  |  | from (days)  |
| discount | DecimalField | non | 0 |  | discount (%)  |

Contrainte `uniq_vr_durationband_code`.

## Extra — extra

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
| kind | CharField | non | equipment |  | type  |
| pricing | CharField | non | per_day |  | pricing  |
| price | DecimalField | non | 0 |  | price  |
| max_days | PositiveSmallIntegerField | non |  |  | days charged at most  |
| excess_after | DecimalField | non |  |  | excess with this insurance  |
| quantity | PositiveSmallIntegerField | non |  |  | units owned  |

Contrainte `uniq_vr_extra_code`.

## DamageType — damage type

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
| zone | CharField | non |  |  | zone  |
| cost | DecimalField | non | 0 |  | flat cost  |

Contrainte `uniq_vr_damagetype_code`.

## FleetVehicle — fleet vehicle

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| plate | CharField | oui |  |  | plate  |
| category | ForeignKey | oui |  | omni_vehicle_rental.Category | category  |
| branch | ForeignKey | non |  | omni_vehicle_rental.Branch | branch  |
| make | CharField | oui |  |  | make  |
| model | CharField | non |  |  | model  |
| vin | CharField | non |  |  | VIN  |
| year | PositiveSmallIntegerField | non |  |  | year  |
| colour | CharField | non |  |  | couleur  |
| acquired_on | DateField | non |  |  | in fleet since  |
| mileage | PositiveIntegerField | non | 0 |  | mileage  |
| fuel_eighths | PositiveSmallIntegerField | non | 8 |  | fuel (eighths)  |
| next_service_km | PositiveIntegerField | non |  |  | next service at (km)  |
| insurance_until | DateField | non |  |  | insured until  |
| status | CharField | non | available |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `vr_vehicle_plate`.

## VehicleDocument — vehicle document

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| kind | CharField | oui |  |  | type  |
| reference | CharField | non |  |  | référence  |
| issuer | CharField | non |  |  | issuer  |
| valid_from | DateField | non |  |  | valable du  |
| valid_until | DateField | oui |  |  | valable jusqu'au  |

## Driver — driver

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| full_name | CharField | oui |  |  | full name  |
| birth_date | DateField | oui |  |  | birth date  |
| licence_number | CharField | oui |  |  | driving licence  |
| licence_country | CharField | non | CM |  | licence country  |
| licence_issued | DateField | non |  |  | licence issued on  |
| licence_expires | DateField | oui |  |  | licence expiry  |
| id_document | CharField | non |  |  | identity document  |
| phone | CharField | non |  |  | téléphone  |
| blacklisted | BooleanField | non | False |  | refused  |
| blacklist_reason | TextField | non |  |  | reason of refusal  |

Contrainte `vr_driver_licence`.

## Reservation — reservation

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
| driver | ForeignKey | non |  | omni_vehicle_rental.Driver | driver  |
| category | ForeignKey | oui |  | omni_vehicle_rental.Category | category  |
| vehicle | ForeignKey | non |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| branch_out | ForeignKey | non |  | omni_vehicle_rental.Branch | pick-up branch  |
| branch_in | ForeignKey | non |  | omni_vehicle_rental.Branch | return branch  |
| start | DateTimeField | oui |  |  | pick-up  |
| end | DateTimeField | oui |  |  | return  |
| channel | CharField | non | counter |  | canal  |
| quoted_amount | DecimalField | non | 0 |  | quoted amount  |
| status | CharField | non | pending |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `vr_res_dates`.

## Agreement — agreement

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
| reservation | OneToOneField | non |  | omni_vehicle_rental.Reservation | reservation  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| contract | ForeignKey | non |  | omni_contracts.Contract | contract  |
| driver | ForeignKey | non |  | omni_vehicle_rental.Driver | driver  |
| vehicle | ForeignKey | oui |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| branch_out | ForeignKey | non |  | omni_vehicle_rental.Branch | pick-up branch  |
| branch_in | ForeignKey | non |  | omni_vehicle_rental.Branch | return branch  |
| driver_name | CharField | oui |  |  | protocole  |
| driver_birth_date | DateField | oui |  |  | driver birth date  |
| licence_number | CharField | oui |  |  | driving licence  |
| licence_expires | DateField | oui |  |  | licence expiry  |
| planned_start | DateTimeField | oui |  |  | planned pick-up  |
| planned_end | DateTimeField | oui |  |  | planned return  |
| out_at | DateTimeField | non |  |  | out at  |
| in_at | DateTimeField | non |  |  | back at  |
| km_out | PositiveIntegerField | non |  |  | km out  |
| km_in | PositiveIntegerField | non |  |  | km in  |
| fuel_out | PositiveSmallIntegerField | non |  |  | fuel out  |
| fuel_in | PositiveSmallIntegerField | non |  |  | fuel in  |
| daily_rate | DecimalField | non | 0 |  | daily rate applied  |
| excess | DecimalField | non | 0 |  | excess applied  |
| deposit | DecimalField | non | 0 |  | deposit taken  |
| days | PositiveSmallIntegerField | non | 0 |  | days  |
| extra_km | PositiveIntegerField | non | 0 |  | extra km  |
| rental_amount | DecimalField | non | 0 |  | rental  |
| options_amount | DecimalField | non | 0 |  | options  |
| one_way_fee | DecimalField | non | 0 |  | one-way fee  |
| extras_amount | DecimalField | non | 0 |  | extra km, fuel, damages  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## AdditionalDriver — additional driver

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | ForeignKey | oui |  | omni_vehicle_rental.Agreement | agreement  |
| driver | ForeignKey | oui |  | omni_vehicle_rental.Driver | driver  |

Contrainte `vr_additional_once`.

## RentalExtra — rental extra

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | ForeignKey | oui |  | omni_vehicle_rental.Agreement | agreement  |
| extra | ForeignKey | oui |  | omni_vehicle_rental.Extra | extra  |
| quantity | PositiveSmallIntegerField | non | 1 |  | quantité  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| amount | DecimalField | non | 0 |  | montant  |

Contrainte `vr_option_once`.

## Extension — extension

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | ForeignKey | oui |  | omni_vehicle_rental.Agreement | agreement  |
| previous_end | DateTimeField | oui |  |  | previous return  |
| new_end | DateTimeField | oui |  |  | new return  |
| reason | CharField | non |  |  | motif  |

## Inspection — inspection

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | ForeignKey | oui |  | omni_vehicle_rental.Agreement | agreement  |
| kind | CharField | oui |  |  | type  |
| km | PositiveIntegerField | oui |  |  | odometer  |
| fuel_eighths | PositiveSmallIntegerField | oui |  |  | fuel (eighths)  |
| damages | JSONField | non |  |  | damages — [{"zone": "front bumper", "description": "", "new": true, "cost": 0}] |
| clean | BooleanField | non | True |  | clean  |
| signed_by_customer | BooleanField | non | False |  | signed by the customer  |

Contrainte `vr_one_inspection_per_kind`.

Contrainte `vr_fuel_eighths`.

## Damage — damage

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| agreement | ForeignKey | non |  | omni_vehicle_rental.Agreement | agreement  |
| damage_type | ForeignKey | non |  | omni_vehicle_rental.DamageType | damage type  |
| zone | CharField | non |  |  | zone  |
| description | CharField | non |  |  | description  |
| cost | DecimalField | non | 0 |  | repair cost  |
| charged_amount | DecimalField | non | 0 |  | charged to the renter  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| repair_ref | CharField | non |  |  | repair order  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Deposit — deposit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agreement | OneToOneField | oui |  | omni_vehicle_rental.Agreement | agreement  |
| method | CharField | non | card |  | method  |
| amount | DecimalField | non | 0 |  | amount held  |
| reference | CharField | non |  |  | référence  |
| retained_amount | DecimalField | non | 0 |  | amount retained  |
| release_due | DateField | non |  |  | to release on  |
| closed_at | DateTimeField | non |  |  | clôturé le  |
| status | CharField | non | held |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## TrafficFine — traffic fine

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| offence_at | DateTimeField | oui |  |  | offence at  |
| reference | CharField | oui |  |  | notice number  |
| authority | CharField | non |  |  | authority  |
| offence | CharField | non |  |  | offence  |
| amount | DecimalField | non | 0 |  | fine  |
| agreement | ForeignKey | non |  | omni_vehicle_rental.Agreement | agreement  |
| admin_fee | DecimalField | non | 0 |  | handling fee  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | received |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `vr_fine_reference`.

## Transfer — transfer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| origin | ForeignKey | oui |  | omni_vehicle_rental.Branch | origin  |
| destination | ForeignKey | oui |  | omni_vehicle_rental.Branch | destination  |
| convoy_driver | ForeignKey | non |  | auth.User | convoy driver  |
| planned_at | DateTimeField | oui |  |  | planned at  |
| departed_at | DateTimeField | non |  |  | departed at  |
| arrived_at | DateTimeField | non |  |  | arrived at  |
| km_out | PositiveIntegerField | non |  |  | km out  |
| km_in | PositiveIntegerField | non |  |  | km in  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `vr_transfer_distinct`.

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
| vehicle | ForeignKey | oui |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| kind | CharField | non | service |  | type  |
| reason | CharField | oui |  |  | motif  |
| starts_at | DateTimeField | oui |  |  | de  |
| expected_end | DateField | non |  |  | expected back on  |
| ended_at | DateTimeField | non |  |  | back at  |
| garage_order_ref | CharField | non |  |  | repair order  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Incident — incident

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vehicle | ForeignKey | oui |  | omni_vehicle_rental.FleetVehicle | vehicle  |
| agreement | ForeignKey | non |  | omni_vehicle_rental.Agreement | agreement  |
| kind | CharField | non | accident |  | type  |
| occurred_at | DateTimeField | oui |  |  | occurred at  |
| place | CharField | non |  |  | place  |
| description | TextField | oui |  |  | description  |
| third_party | CharField | non |  |  | third party  |
| police_report | CharField | non |  |  | police report  |
| insurer_ref | CharField | non |  |  | insurer claim number  |
| estimated_cost | DecimalField | non | 0 |  | estimated cost  |
| insurer_paid | DecimalField | non | 0 |  | paid by the insurer  |
| status | CharField | non | declared |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
