# Dictionnaire de données — Transit / logistique

Généré depuis `models.py`.


## Incoterm — incoterm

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
| seller_pays_freight | BooleanField | non | False |  | seller pays the main carriage  |
| seller_pays_insurance | BooleanField | non | False |  | seller pays the insurance  |
| sea_only | BooleanField | non | False |  | sea and inland waterway only  |
| risk_transfer | CharField | non |  |  | transfer of risk  |

Contrainte `uniq_ff_incoterm_code`.

## DocumentType — document type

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

Contrainte `uniq_ff_documenttype_code`.

## CustomsRegime — customs regime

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
| direction | CharField | non | import |  | sens  |

Contrainte `uniq_ff_customsregime_code`.

## Place — place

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
| unlocode | CharField | non |  |  | UN/LOCODE  |
| country | CharField | non |  |  | pays  |
| kind | CharField | non | port |  | type  |

Contrainte `uniq_ff_place_code`.

## Carrier — carrier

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
| mode | CharField | non | sea |  | mode  |
| scac | CharField | non |  |  | SCAC / IATA code  |

Contrainte `uniq_ff_carrier_code`.

## FreeTimeRule — free time rule

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| carrier | ForeignKey | oui |  | omni_freight_forwarding.Carrier | carrier  |
| kind | CharField | non | demurrage |  | type  |
| size | CharField | non | 20 |  | size  |
| free_days | PositiveSmallIntegerField | non | 10 |  | free days  |
| rate | DecimalField | non | 0 |  | daily rate (first tier)  |
| tier_days | PositiveSmallIntegerField | non | 10 |  | days of the first tier  |
| rate_after | DecimalField | non | 0 |  | daily rate after  |

Contrainte `ff_freetime_once`.

## Terminal — terminal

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
| place | ForeignKey | non |  | omni_freight_forwarding.Place | place  |
| storage_free_days | PositiveSmallIntegerField | non | 7 |  | storage free days  |
| storage_rate_20 | DecimalField | non | 0 |  | storage per day (20')  |
| storage_rate_40 | DecimalField | non | 0 |  | storage per day (40')  |

Contrainte `uniq_ff_terminal_code`.

## HsCode — hs code

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | CharField | oui |  |  | HS code  |
| description | CharField | oui |  |  | description  |
| duty_rate | DecimalField | non | 0 |  | duty %  |
| vat_rate | DecimalField | non | 0 |  | VAT %  |
| other_taxes_rate | DecimalField | non | 0 |  | other taxes %  |

Contrainte `uniq_ff_hscode_code`.

## Quotation — quotation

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
| direction | CharField | non | import |  | sens  |
| mode | CharField | non | sea |  | mode  |
| incoterm | CharField | non | FOB |  | Incoterm 2020  |
| origin | CharField | oui |  |  | origin  |
| destination | CharField | oui |  |  | destination  |
| goods_description | CharField | non |  |  | goods  |
| valid_until | DateField | non |  |  | valable jusqu'au  |
| total | DecimalField | non | 0 |  | total  |
| shipment | ForeignKey | non |  | omni_freight_forwarding.Shipment | shipment  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## QuotationLine — quotation line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| quotation | ForeignKey | oui |  | omni_freight_forwarding.Quotation | quotation  |
| kind | CharField | non | service |  | type  |
| label | CharField | oui |  |  | libellé  |
| cost | DecimalField | non | 0 |  | expected cost  |
| amount | DecimalField | non | 0 |  | price  |

## Shipment — shipment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | file number  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| shipper | CharField | non |  |  | shipper  |
| consignee | CharField | non |  |  | consignee  |
| direction | CharField | non | import |  | sens  |
| mode | CharField | non | sea |  | mode  |
| incoterm | CharField | non | CIF |  | Incoterm 2020  |
| regime | ForeignKey | non |  | omni_freight_forwarding.CustomsRegime | customs regime  |
| origin | CharField | oui |  |  | origin (port / airport)  |
| destination | CharField | oui |  |  | destination  |
| port_of_loading | ForeignKey | non |  | omni_freight_forwarding.Place | port of loading  |
| port_of_discharge | ForeignKey | non |  | omni_freight_forwarding.Place | port of discharge  |
| carrier_ref | ForeignKey | non |  | omni_freight_forwarding.Carrier | shipping line / airline  |
| terminal | ForeignKey | non |  | omni_freight_forwarding.Terminal | terminal  |
| transport_document | CharField | non |  |  | B/L, AWB or CMR  |
| carrier | CharField | non |  |  | carrier, vessel or flight  |
| eta | DateField | non |  |  | expected arrival  |
| arrived_on | DateField | non |  |  | actual arrival  |
| goods_description | TextField | non |  |  | goods  |
| goods_value | DecimalField | non | 0 |  | goods value (customs)  |
| currency | CharField | non | XAF |  | devise  |
| exchange_rate | DecimalField | non | 1 |  | exchange rate to local currency  |
| chargeable_weight | DecimalField | non | 0 |  | chargeable weight (kg)  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | opened |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `ff_shipment_number`.

## ShipmentDocument — shipment document

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| doc_type | ForeignKey | oui |  | omni_freight_forwarding.DocumentType | document type  |
| reference | CharField | non |  |  | référence  |
| received_on | DateField | non |  |  | received on  |
| state | CharField | non | expected |  | état  |

Contrainte `ff_document_once`.

## Package — package

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| kind | CharField | non | pallet |  | type  |
| count | PositiveIntegerField | non | 1 |  | count  |
| gross_weight_kg | DecimalField | oui |  |  | gross weight kg  |
| volume_m3 | DecimalField | non | 0 |  | volume m³  |
| marks | CharField | non |  |  | marks and numbers  |

## Container — container

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| number | CharField | oui |  |  | container number (ISO 6346)  |
| type | CharField | non | 40DV |  | type  |
| seal | CharField | non |  |  | seal  |
| gross_weight_kg | DecimalField | non |  |  | gross weight kg  |
| free_days | PositiveSmallIntegerField | non | 10 |  | free days  |
| discharged_on | DateField | non |  |  | discharged on  |
| gate_out_on | DateField | non |  |  | left the terminal on  |
| returned_on | DateField | non |  |  | empty returned on  |

Contrainte `ff_container_unique`.

## Haulage — haulage

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| container | ForeignKey | non |  | omni_freight_forwarding.Container | container  |
| haulier | ForeignKey | non |  | omni_contacts.Contact | haulier  |
| truck_plate | CharField | non |  |  | truck  |
| driver_name | CharField | non |  |  | protocole  |
| delivery_address | CharField | oui |  |  | delivery address  |
| planned_on | DateField | oui |  |  | planned on  |
| departed_at | DateTimeField | non |  |  | departed at  |
| delivered_at | DateTimeField | non |  |  | delivered at  |
| received_by | CharField | non |  |  | received by  |
| cost | DecimalField | non | 0 |  | cost  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Declaration — declaration

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| regime | CharField | non | IM4 |  | customs regime — e.g. IM4 release for consumption, IM7 warehousing, EX1, T1 transit |
| customs_reference | CharField | non |  |  | customs reference  |
| duties | DecimalField | non | 0 |  | duties  |
| taxes | DecimalField | non | 0 |  | VAT and taxes  |
| total | DecimalField | non | 0 |  | total to pay  |
| receipt | CharField | non |  |  | payment receipt  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## DeclarationLine — declaration line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| declaration | ForeignKey | oui |  | omni_freight_forwarding.Declaration | declaration  |
| hs | ForeignKey | non |  | omni_freight_forwarding.HsCode | tariff line  |
| hs_code | CharField | oui |  |  | HS code  |
| description | CharField | oui |  |  | description  |
| origin_country | CharField | non |  |  | origin country  |
| customs_value | DecimalField | non | 0 |  | customs value  |
| duty_rate | DecimalField | non | 0 |  | duty %  |
| vat_rate | DecimalField | non | 0 |  | VAT %  |
| other_taxes_rate | DecimalField | non | 0 |  | other taxes %  |

## Charge — charge

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| kind | CharField | oui |  |  | type  |
| label | CharField | oui |  |  | libellé  |
| amount | DecimalField | non | 0 |  | montant  |
| cost | DecimalField | non | 0 |  | our cost  |
| estimated | BooleanField | non | False |  | estimate (from the quotation)  |
| receipt | CharField | non |  |  | supporting receipt  |
| supplier | ForeignKey | non |  | omni_contacts.Contact | supplier  |

## Advance — advance

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| received_on | DateField | oui |  |  | received on  |
| amount | DecimalField | non | 0 |  | montant  |
| method | CharField | non | transfer |  | method  |
| reference | CharField | non |  |  | référence  |

## Subcontract — subcontract

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| supplier | ForeignKey | oui |  | omni_contacts.Contact | supplier  |
| service | CharField | oui |  |  | service  |
| cost | DecimalField | non | 0 |  | cost  |
| resale_price | DecimalField | non | 0 |  | price to the customer  |
| rebill_as | CharField | non | service |  | re-billed as  |
| supplier_invoice | CharField | non |  |  | supplier invoice  |
| status | CharField | non | ordered |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## TrackingEvent — tracking event

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| date | DateTimeField | oui |  |  | date  |
| location | CharField | non |  |  | lieu  |
| code | CharField | oui |  |  | événement  |
| note | CharField | non |  |  | note  |
| visible_to_customer | BooleanField | non | True |  | visible to the customer  |

## CargoClaim — cargo claim

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| shipment | ForeignKey | oui |  | omni_freight_forwarding.Shipment | shipment  |
| kind | CharField | non | damage |  | type  |
| against | CharField | non | carrier |  | against  |
| found_on | DateField | oui |  |  | found on  |
| description | TextField | oui |  |  | description  |
| amount_claimed | DecimalField | non | 0 |  | amount claimed  |
| amount_settled | DecimalField | non | 0 |  | amount settled  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
