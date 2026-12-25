# Dictionnaire de données — Coursier / livraison à la demande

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
| lat | DecimalField | non |  |  | centre latitude  |
| lng | DecimalField | non |  |  | centre longitude  |
| radius_km | DecimalField | non | 2 |  | radius km  |

Contrainte `uniq_courier_zone_code`.

## ZoneFare — zone fare

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| from_zone | ForeignKey | oui |  | omni_courier.Zone | from zone  |
| to_zone | ForeignKey | oui |  | omni_courier.Zone | to zone  |
| price | DecimalField | non | 0 |  | price  |

Contrainte `courier_zonefare_once`.

## ServiceLevel — service level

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
| multiplier | DecimalField | non | 1 |  | price multiplier  |
| max_minutes | PositiveIntegerField | non | 120 |  | promised delivery time (minutes)  |

Contrainte `uniq_courier_servicelevel_code`.

## IncidentType — incident type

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
| fails_delivery | BooleanField | non | True |  | the delivery fails  |
| returns_to_sender | BooleanField | non | True |  | goods return to the sender  |

Contrainte `uniq_courier_incidenttype_code`.

## Merchant — merchant

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | contact  |
| billing | CharField | non | from_cod |  | billing  |
| cod_fee_rate | DecimalField | non | 0 |  | cash-on-delivery fee %  |
| payout_phone | CharField | non |  |  | payout mobile money number  |
| is_active | BooleanField | non | True |  | actif  |

## MerchantPayout — merchant payout

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| merchant | ForeignKey | oui |  | omni_courier.Merchant | merchant  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | vers  |
| order_count | PositiveIntegerField | non | 0 |  | orders  |
| cod_collected | DecimalField | non | 0 |  | cash collected  |
| delivery_fees | DecimalField | non | 0 |  | delivery prices deducted  |
| cod_fees | DecimalField | non | 0 |  | cash-on-delivery fees  |
| net | DecimalField | non | 0 |  | net to pay  |
| reference | CharField | non |  |  | payment reference  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Courier — courier

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| user | ForeignKey | non |  | auth.User | app account  |
| name | CharField | oui |  |  | nom  |
| phone | CharField | oui |  |  | téléphone  |
| vehicle | CharField | non | moto |  | vehicle  |
| plate | CharField | non |  |  | plate  |
| home_zone | ForeignKey | non |  | omni_courier.Zone | home zone  |
| employment | CharField | non | freelance |  | employment  |
| commission_rate | DecimalField | non | 0 |  | commission % of the price  |
| cash_limit | DecimalField | non | 0 |  | cash limit held  |
| status | CharField | non | off |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| lat | DecimalField | non |  |  | lat  |
| lng | DecimalField | non |  |  | lng  |
| seen_at | DateTimeField | non |  |  | seen at  |

## CourierDocument — courier document

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| courier | ForeignKey | oui |  | omni_courier.Courier | courier  |
| kind | CharField | oui |  |  | type  |
| number | CharField | non |  |  | numéro  |
| expires_on | DateField | non |  |  | expires on  |

## CourierPayout — courier payout

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| courier | ForeignKey | oui |  | omni_courier.Courier | courier  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | vers  |
| deliveries | PositiveIntegerField | non | 0 |  | deliveries  |
| amount | DecimalField | non | 0 |  | montant  |
| reference | CharField | non |  |  | payment reference  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Route — route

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
| courier | ForeignKey | oui |  | omni_courier.Courier | courier  |
| date | DateField | oui |  |  | date  |
| zone | ForeignKey | non |  | omni_courier.Zone | zone  |
| distance_km | DecimalField | non | 0 |  | planned distance km  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## CourierOrder — courier order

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
| merchant | ForeignKey | non |  | omni_courier.Merchant | merchant  |
| service_level | ForeignKey | non |  | omni_courier.ServiceLevel | service level  |
| route | ForeignKey | non |  | omni_courier.Route | route  |
| sequence | PositiveSmallIntegerField | non | 0 |  | order in the route  |
| pickup_address | CharField | oui |  |  | pickup address  |
| pickup_lat | DecimalField | non |  |  | pickup lat  |
| pickup_lng | DecimalField | non |  |  | pickup lng  |
| pickup_zone | ForeignKey | non |  | omni_courier.Zone | pickup zone  |
| dropoff_address | CharField | oui |  |  | delivery address  |
| dropoff_lat | DecimalField | non |  |  | dropoff lat  |
| dropoff_lng | DecimalField | non |  |  | dropoff lng  |
| dropoff_zone | ForeignKey | non |  | omni_courier.Zone | dropoff zone  |
| recipient_name | CharField | oui |  |  | destinataire  |
| recipient_phone | CharField | oui |  |  | recipient phone  |
| description | CharField | non |  |  | parcel  |
| weight_kg | DecimalField | non | 0 |  | weight kg  |
| scheduled_for | DateTimeField | non |  |  | scheduled for  |
| distance_km | DecimalField | non | 0 |  | distance km  |
| price | DecimalField | non | 0 |  | price  |
| cod_amount | DecimalField | non | 0 |  | cash to collect on delivery  |
| courier | ForeignKey | non |  | omni_courier.Courier | courier  |
| delivery_code | CharField | oui |  |  | delivery code  |
| assigned_at | DateTimeField | non |  |  | assigned at  |
| picked_at | DateTimeField | non |  |  | picked at  |
| delivered_at | DateTimeField | non |  |  | delivered at  |
| delivered_to | CharField | non |  |  | handed to  |
| proof_photo | CharField | non |  |  | photo proof (file)  |
| late | BooleanField | non | False |  | late against the promise  |
| payment_number | CharField | non |  |  | payment (module 28)  |
| cod_remitted | BooleanField | non | False |  | cash remitted by the courier  |
| remittance | ForeignKey | non |  | omni_courier.CashRemittance | remittance  |
| courier_payout | ForeignKey | non |  | omni_courier.CourierPayout | courier payout  |
| merchant_payout | ForeignKey | non |  | omni_courier.MerchantPayout | merchant payout  |
| status | CharField | non | created |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Stop — stop

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_courier.CourierOrder | order  |
| sequence | PositiveSmallIntegerField | non | 1 |  | sequence  |
| kind | CharField | non | dropoff |  | type  |
| address | CharField | oui |  |  | adresse  |
| lat | DecimalField | non |  |  | lat  |
| lng | DecimalField | non |  |  | lng  |
| contact_name | CharField | non |  |  | contact  |
| contact_phone | CharField | non |  |  | téléphone  |
| cod_amount | DecimalField | non | 0 |  | cash to collect  |
| done_at | DateTimeField | non |  |  | done at  |
| state | CharField | non | pending |  | état  |

## OrderEvent — order event

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_courier.CourierOrder | order  |
| code | CharField | oui |  |  | événement  |
| at | DateTimeField | oui |  |  | at  |
| lat | DecimalField | non |  |  | lat  |
| lng | DecimalField | non |  |  | lng  |
| note | CharField | non |  |  | note  |

## TrackPoint — track point

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| courier | ForeignKey | oui |  | omni_courier.Courier | courier  |
| order | ForeignKey | non |  | omni_courier.CourierOrder | order  |
| lat | DecimalField | oui |  |  | lat  |
| lng | DecimalField | oui |  |  | lng  |
| at | DateTimeField | oui |  |  | at  |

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
| order | ForeignKey | oui |  | omni_courier.CourierOrder | order  |
| type | ForeignKey | oui |  | omni_courier.IncidentType | type  |
| at | DateTimeField | oui |  |  | at  |
| note | TextField | non |  |  | note  |
| resolution | TextField | non |  |  | resolution  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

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
| courier | ForeignKey | oui |  | omni_courier.Courier | courier  |
| date | DateField | oui |  |  | date  |
| expected | DecimalField | non | 0 |  | expected  |
| received | DecimalField | non | 0 |  | received  |
| difference | DecimalField | non | 0 |  | écart  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Rating — rating

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | OneToOneField | oui |  | omni_courier.CourierOrder | order  |
| score | PositiveSmallIntegerField | oui |  |  | score (1–5)  |
| comment | CharField | non |  |  | commentaire  |
