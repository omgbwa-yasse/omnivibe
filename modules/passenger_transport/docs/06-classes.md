# Dictionnaire de données — Transport de voyageurs

Généré depuis `models.py`.


## Station — station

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
| city | CharField | oui |  |  | ville  |
| address | CharField | non |  |  | adresse  |
| phone | CharField | non |  |  | téléphone  |
| parcel_desk | BooleanField | non | True |  | parcel desk  |

Contrainte `uniq_pt_station_code`.

## Line — line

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
| name | CharField | oui |  |  | nom  |
| distance_km | PositiveIntegerField | non |  |  | distance (km)  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `uniq_pt_line_code`.

## LineStop — line stop

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| line | ForeignKey | oui |  | omni_passenger_transport.Line | line  |
| station | ForeignKey | oui |  | omni_passenger_transport.Station | station  |
| order | PositiveSmallIntegerField | oui |  |  | order  |
| minutes_from_start | PositiveIntegerField | non | 0 |  | minutes after departure  |

Contrainte `pt_stop_order`.

Contrainte `pt_stop_station`.

## Fare — fare

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| line | ForeignKey | oui |  | omni_passenger_transport.Line | line  |
| origin | ForeignKey | oui |  | omni_passenger_transport.Station | origin  |
| destination | ForeignKey | oui |  | omni_passenger_transport.Station | destination  |
| price | DecimalField | non | 0 |  | price  |
| approved_ref | CharField | non |  |  | approval reference  |

Contrainte `pt_fare_unique`.

## TravelClass — travel class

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
| coefficient | DecimalField | non | 1 |  | fare coefficient  |
| free_baggage_kg | PositiveSmallIntegerField | non | 20 |  | free baggage (kg)  |

Contrainte `uniq_pt_travelclass_code`.

## SeatLayout — seat layout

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
| rows | PositiveSmallIntegerField | oui |  |  | rows  |
| per_row | PositiveSmallIntegerField | non | 4 |  | seats per row  |
| blocked | JSONField | non |  |  | seats not sold — [1, 2] |

Contrainte `uniq_pt_seatlayout_code`.

## Bus — bus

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
| seats | PositiveSmallIntegerField | oui |  |  | passenger seats  |
| comfort | CharField | non | standard |  | class  |
| travel_class | ForeignKey | non |  | omni_passenger_transport.TravelClass | travel class  |
| layout | ForeignKey | non |  | omni_passenger_transport.SeatLayout | seat layout  |
| make | CharField | non |  |  | make  |
| parcel_capacity_kg | PositiveIntegerField | non | 500 |  | parcel capacity (kg)  |
| mileage | PositiveIntegerField | non | 0 |  | mileage  |
| garage_order_ref | CharField | non |  |  | repair order  |
| status | CharField | non | in_service |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `pt_bus_plate`.

## BusDocument — bus document

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bus | ForeignKey | oui |  | omni_passenger_transport.Bus | bus  |
| kind | CharField | oui |  |  | type  |
| reference | CharField | non |  |  | référence  |
| valid_until | DateField | oui |  |  | valable jusqu'au  |

## CrewMember — crew member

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
| role | CharField | non | driver |  | role  |
| licence_number | CharField | non |  |  | driving licence  |
| licence_category | CharField | non |  |  | licence category — D, D1, DE… |
| licence_expires | DateField | non |  |  | licence expiry  |
| medical_until | DateField | non |  |  | medically fit until  |
| phone | CharField | non |  |  | téléphone  |
| is_active | BooleanField | non | True |  | actif  |

## Timetable — timetable

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| line | ForeignKey | oui |  | omni_passenger_transport.Line | line  |
| departure_time | TimeField | oui |  |  | departure time  |
| weekdays | CharField | non | 1234567 |  | days (1 = Monday)  |
| bus | ForeignKey | non |  | omni_passenger_transport.Bus | usual bus  |
| valid_from | DateField | oui |  |  | valable du  |
| valid_until | DateField | non |  |  | valable jusqu'au  |
| is_active | BooleanField | non | True |  | actif  |

## Trip — trip

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| line | ForeignKey | oui |  | omni_passenger_transport.Line | line  |
| bus | ForeignKey | oui |  | omni_passenger_transport.Bus | bus  |
| timetable | ForeignKey | non |  | omni_passenger_transport.Timetable | timetable  |
| driver | ForeignKey | non |  | omni_contacts.Contact | driver  |
| departure | DateTimeField | oui |  |  | departure  |
| departed_at | DateTimeField | non |  |  | departed at  |
| arrived_at | DateTimeField | non |  |  | arrived at  |
| km_out | PositiveIntegerField | non |  |  | km out  |
| km_in | PositiveIntegerField | non |  |  | km in  |
| delay_minutes | PositiveIntegerField | non | 0 |  | delay (minutes)  |
| status | CharField | non | scheduled |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## TripCrew — trip crew

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| trip | ForeignKey | oui |  | omni_passenger_transport.Trip | trip  |
| member | ForeignKey | oui |  | omni_passenger_transport.CrewMember | member  |
| driving_minutes | PositiveIntegerField | non | 0 |  | planned driving (minutes)  |

Contrainte `pt_crew_once`.

## TripIncident — trip incident

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| trip | ForeignKey | oui |  | omni_passenger_transport.Trip | trip  |
| kind | CharField | non | delay |  | type  |
| occurred_at | DateTimeField | oui |  |  | occurred at  |
| place | CharField | non |  |  | place  |
| delay_minutes | PositiveIntegerField | non | 0 |  | delay (minutes)  |
| description | TextField | non |  |  | description  |

## TripExpense — trip expense

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| trip | ForeignKey | oui |  | omni_passenger_transport.Trip | trip  |
| kind | CharField | non | fuel |  | type  |
| amount | DecimalField | non | 0 |  | montant  |
| receipt | CharField | non |  |  | receipt  |
| description | CharField | non |  |  | description  |

## PassengerType — passenger type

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
| discount | DecimalField | non | 0 |  | discount (%)  |
| proof_required | BooleanField | non | False |  | proof required  |

Contrainte `uniq_pt_passengertype_code`.

## SeatHold — seat hold

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| trip | ForeignKey | oui |  | omni_passenger_transport.Trip | trip  |
| origin | ForeignKey | oui |  | omni_passenger_transport.Station | origin  |
| destination | ForeignKey | oui |  | omni_passenger_transport.Station | destination  |
| seat | PositiveSmallIntegerField | oui |  |  | seat  |
| passenger_name | CharField | oui |  |  | passenger  |
| passenger_phone | CharField | non |  |  | téléphone  |
| expires_at | DateTimeField | oui |  |  | held until  |
| ticket | ForeignKey | non |  | omni_passenger_transport.Ticket | ticket  |
| status | CharField | non | held |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Ticket — ticket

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
| trip | ForeignKey | oui |  | omni_passenger_transport.Trip | trip  |
| origin | ForeignKey | oui |  | omni_passenger_transport.Station | origin  |
| destination | ForeignKey | oui |  | omni_passenger_transport.Station | destination  |
| passenger_name | CharField | oui |  |  | passenger  |
| passenger_phone | CharField | non |  |  | téléphone  |
| id_document | CharField | non |  |  | identity document  |
| passenger_type | ForeignKey | non |  | omni_passenger_transport.PassengerType | passenger type  |
| seat | PositiveSmallIntegerField | oui |  |  | seat  |
| price | DecimalField | non | 0 |  | price  |
| refunded | DecimalField | non | 0 |  | refunded  |
| sold_at_station | ForeignKey | non |  | omni_passenger_transport.Station | sold at  |
| channel | CharField | non | counter |  | canal  |
| sale_ref | CharField | non |  |  | sale (POS ticket or invoice)  |
| remittance | ForeignKey | non |  | omni_passenger_transport.CashRemittance | remittance  |
| boarded_at | DateTimeField | non |  |  | boarded at  |
| status | CharField | non | paid |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Baggage — baggage

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| ticket | ForeignKey | oui |  | omni_passenger_transport.Ticket | ticket  |
| tag | CharField | oui |  |  | tag  |
| pieces | PositiveSmallIntegerField | non | 1 |  | pieces  |
| weight_kg | DecimalField | oui |  |  | weight kg  |
| excess_fee | DecimalField | non | 0 |  | excess fee  |
| sale_ref | CharField | non |  |  | sale  |

Contrainte `pt_baggage_weight`.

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
| number | CharField | non |  |  | numéro  |
| trip | ForeignKey | non |  | omni_passenger_transport.Trip | trip  |
| sender | ForeignKey | oui |  | omni_contacts.Contact | sender  |
| receiver_name | CharField | oui |  |  | receiver  |
| receiver_phone | CharField | oui |  |  | receiver phone  |
| origin | ForeignKey | oui |  | omni_passenger_transport.Station | origin  |
| destination | ForeignKey | oui |  | omni_passenger_transport.Station | destination  |
| description | CharField | oui |  |  | contenu  |
| weight_kg | DecimalField | oui |  |  | weight kg  |
| declared_value | DecimalField | non | 0 |  | declared value  |
| price | DecimalField | non | 0 |  | price  |
| storage_fee | DecimalField | non | 0 |  | storage fee  |
| pickup_code | CharField | oui |  |  | pickup code  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| arrived_at | DateTimeField | non |  |  | arrived at  |
| delivered_at | DateTimeField | non |  |  | delivered at  |
| status | CharField | non | registered |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `pt_parcel_weight`.

## ParcelEvent — parcel event

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| parcel | ForeignKey | oui |  | omni_passenger_transport.Parcel | parcel  |
| status | CharField | oui |  |  | statut  |
| station | ForeignKey | non |  | omni_passenger_transport.Station | station  |
| at | DateTimeField | oui |  |  | at  |
| note | CharField | non |  |  | note  |

## CashRemittance — cash remittance

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| station | ForeignKey | oui |  | omni_passenger_transport.Station | station  |
| day | DateField | oui |  |  | day  |
| agent | ForeignKey | non |  | auth.User | agent  |
| expected | DecimalField | non | 0 |  | expected  |
| declared | DecimalField | non | 0 |  | declared  |
| gap | DecimalField | non | 0 |  | gap  |
| bank_ref | CharField | non |  |  | deposit reference  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `pt_remittance_once`.

## Complaint — complaint

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| kind | CharField | non | other |  | type  |
| ticket | ForeignKey | non |  | omni_passenger_transport.Ticket | ticket  |
| parcel | ForeignKey | non |  | omni_passenger_transport.Parcel | parcel  |
| customer_name | CharField | oui |  |  | customer  |
| customer_phone | CharField | non |  |  | téléphone  |
| description | TextField | oui |  |  | description  |
| answer | TextField | non |  |  | answer  |
| compensation | DecimalField | non | 0 |  | compensation  |
| due_on | DateField | non |  |  | answer due on  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
