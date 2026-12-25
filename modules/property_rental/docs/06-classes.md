# Dictionnaire de données — Gestion locative

Généré depuis `models.py`.


## PropertyType — property type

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
| is_residential | BooleanField | non | True |  | residential  |

Contrainte `uniq_rental_propertytype_code`.

## ChargeType — charge type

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
| recoverable | BooleanField | non | True |  | recoverable from the tenant  |

Contrainte `uniq_rental_chargetype_code`.

## ReminderLevel — reminder level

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
| days_late | PositiveSmallIntegerField | non | 5 |  | days late  |
| fee | DecimalField | non | 0 |  | reminder fee  |
| message | TextField | non |  |  | message  |

Contrainte `uniq_rental_reminderlevel_code`.

## IndexSeries — index series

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

Contrainte `uniq_rental_indexseries_code`.

## IndexValue — index value

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| series | ForeignKey | oui |  | omni_property_rental.IndexSeries | series  |
| period | DateField | oui |  |  | period (first day)  |
| value | DecimalField | oui |  |  | value  |

Contrainte `rental_one_index_value`.

## ManagementMandate — management mandate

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
| owner | ForeignKey | oui |  | omni_contacts.Contact | owner  |
| start_date | DateField | oui |  |  | début  |
| end_date | DateField | non |  |  | fin  |
| fee_rate | DecimalField | non | 10 |  | fee %  |
| fee_basis | CharField | non | rent |  | fee basis  |
| payout_day | PositiveSmallIntegerField | non | 10 |  | payout day  |
| bank_account | CharField | non |  |  | owner bank account  |
| origin | CharField | non |  |  | origin — agency mandate (module 61) |
| state | CharField | non | active |  | état  |

Contrainte `uniq_rental_mandate`.

## Property — property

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
| type | ForeignKey | oui |  | omni_property_rental.PropertyType | type  |
| parent | ForeignKey | non |  | omni_property_rental.Property | building  |
| owner | ForeignKey | non |  | omni_contacts.Contact | owner (landlord)  |
| mandate | ForeignKey | non |  | omni_property_rental.ManagementMandate | management mandate  |
| address | CharField | non |  |  | adresse  |
| city | CharField | non |  |  | ville  |
| floor | CharField | non |  |  | floor  |
| land_title | CharField | non |  |  | land title / cadastre  |
| surface | DecimalField | non |  |  | surface m²  |
| rooms | PositiveSmallIntegerField | non |  |  | rooms  |
| furnished | BooleanField | non | False |  | furnished  |
| water_meter | CharField | non |  |  | water meter  |
| power_meter | CharField | non |  |  | electricity meter  |
| reference_rent | DecimalField | non | 0 |  | reference rent  |
| reference_charges | DecimalField | non | 0 |  | reference charges  |
| status | CharField | non | available |  | statut  |

Contrainte `uniq_rental_property_code`.

## Equipment — equipment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| property | ForeignKey | oui |  | omni_property_rental.Property | property  |
| name | CharField | oui |  |  | nom  |
| brand | CharField | non |  |  | brand / model  |
| serial | CharField | non |  |  | serial number  |
| installed_on | DateField | non |  |  | installed on  |
| warranty_until | DateField | non |  |  | warranty until  |
| condition | CharField | non | good |  | condition  |

## Lease — lease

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
| kind | CharField | non | residential |  | type  |
| property | ForeignKey | oui |  | omni_property_rental.Property | property  |
| tenant | ForeignKey | oui |  | omni_contacts.Contact | tenant  |
| guarantor | ForeignKey | non |  | omni_contacts.Contact | guarantor  |
| contract | ForeignKey | non |  | omni_contracts.Contract | contract (module 76)  |
| start_date | DateField | oui |  |  | début  |
| end_date | DateField | non |  |  | fin  |
| periodicity | CharField | non | monthly |  | periodicity  |
| payment_day | PositiveSmallIntegerField | non | 5 |  | payment day  |
| rent | DecimalField | non | 0 |  | rent  |
| charges | DecimalField | non | 0 |  | charges  |
| charges_mode | CharField | non | provision |  | charges  |
| currency | CharField | non | XAF |  | devise  |
| deposit | DecimalField | non | 0 |  | security deposit  |
| deposit_received | DecimalField | non | 0 |  | deposit received  |
| index_series | ForeignKey | non |  | omni_property_rental.IndexSeries | revision index  |
| index_base | DecimalField | non |  |  | base index value  |
| indexation_rate | DecimalField | non | 0 |  | yearly indexation %  |
| last_indexed_on | DateField | non |  |  | last indexation  |
| notice_months | PositiveSmallIntegerField | non | 3 |  | notice (months)  |
| notice_date | DateField | non |  |  | notice given on  |
| deposit_refunded | DecimalField | non | 0 |  | deposit refunded  |
| deposit_deductions | DecimalField | non | 0 |  | deposit deductions  |
| deposit_refunded_on | DateField | non |  |  | deposit refunded on  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | motif  |
| activated_at | DateTimeField | non |  |  | activated at  |

Contrainte `uniq_rental_lease`.

Contrainte `rental_one_running_lease_per_property`.

Contrainte `rental_lease_dates`.

Contrainte `rental_payment_day`.

## Guarantee — guarantee

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| lease | ForeignKey | oui |  | omni_property_rental.Lease | lease  |
| kind | CharField | non | person |  | type  |
| guarantor | ForeignKey | non |  | omni_contacts.Contact | guarantor  |
| reference | CharField | non |  |  | référence  |
| amount | DecimalField | non | 0 |  | amount covered  |
| valid_until | DateField | non |  |  | valable jusqu'au  |

## RentRevision — rent revision

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| lease | ForeignKey | oui |  | omni_property_rental.Lease | lease  |
| effective_on | DateField | oui |  |  | effective on  |
| old_rent | DecimalField | non | 0 |  | old rent  |
| new_rent | DecimalField | non | 0 |  | new rent  |
| index_old | DecimalField | non |  |  | old index  |
| index_new | DecimalField | non |  |  | new index  |
| capped | BooleanField | non | False |  | capped (P09)  |

## RentCall — rent call

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| lease | ForeignKey | oui |  | omni_property_rental.Lease | lease  |
| kind | CharField | non | rent |  | type  |
| label | CharField | non |  |  | libellé  |
| period_start | DateField | oui |  |  | period start  |
| period_end | DateField | oui |  |  | period end  |
| due_date | DateField | oui |  |  | échéance  |
| rent | DecimalField | non | 0 |  | rent  |
| charges | DecimalField | non | 0 |  | charges  |
| total | DecimalField | non | 0 |  | total  |
| amount_paid | DecimalField | non | 0 |  | amount paid  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| receipt_number | CharField | non |  |  | receipt number  |
| status | CharField | non | due |  | statut  |
| status_reason | TextField | non |  |  | motif  |
| reminders_sent | PositiveSmallIntegerField | non | 0 |  | reminders sent  |

Contrainte `rental_one_call_per_period`.

## TenantPayment — tenant payment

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
| lease | ForeignKey | oui |  | omni_property_rental.Lease | lease  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| method | CharField | non | cash |  | method  |
| reference | CharField | non |  |  | référence  |
| allocated | DecimalField | non | 0 |  | allocated  |

Contrainte `uniq_rental_payment`.

## Allocation — allocation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| payment | ForeignKey | oui |  | omni_property_rental.TenantPayment | payment  |
| call | ForeignKey | oui |  | omni_property_rental.RentCall | call  |
| amount | DecimalField | non | 0 |  | montant  |

## Reminder — reminder

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| call | ForeignKey | oui |  | omni_property_rental.RentCall | call  |
| level | ForeignKey | oui |  | omni_property_rental.ReminderLevel | level  |
| sent_on | DateField | oui |  |  | sent on  |
| balance | DecimalField | non | 0 |  | balance at the time  |
| fee_call | ForeignKey | non |  | omni_property_rental.RentCall | fee call  |

Contrainte `rental_one_reminder_per_level`.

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
| lease | ForeignKey | oui |  | omni_property_rental.Lease | lease  |
| kind | CharField | oui |  |  | type  |
| date | DateField | oui |  |  | date  |
| rooms | JSONField | non |  |  | rooms — [{"room": "Salon", "state": "good|fair|poor", "notes": ""}] |
| meters | JSONField | non |  |  | meter readings  |
| keys | PositiveSmallIntegerField | non | 0 |  | keys handed  |
| signed_by_tenant | BooleanField | non | False |  | signed by the tenant  |
| notes | TextField | non |  |  | notes  |

Contrainte `rental_one_inspection_per_kind`.

## InspectionItem — inspection item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| inspection | ForeignKey | oui |  | omni_property_rental.Inspection | inspection  |
| room | CharField | oui |  |  | room  |
| element | CharField | oui |  |  | element  |
| state | CharField | non | good |  | état  |
| notes | CharField | non |  |  | notes  |
| photo | CharField | non |  |  | photo (link)  |

Contrainte `rental_one_item_per_element`.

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
| property | ForeignKey | oui |  | omni_property_rental.Property | property  |
| lease | ForeignKey | non |  | omni_property_rental.Lease | lease  |
| equipment | ForeignKey | non |  | omni_property_rental.Equipment | equipment  |
| title | CharField | oui |  |  | titre  |
| description | TextField | non |  |  | description  |
| urgency | CharField | non | normal |  | urgency  |
| supplier | ForeignKey | non |  | omni_contacts.Contact | supplier  |
| under_warranty | BooleanField | non | False |  | under warranty  |
| charged_to | CharField | non | owner |  | charged to  |
| cost | DecimalField | non | 0 |  | cost  |
| done_on | DateField | non |  |  | done on  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## ChargeExpense — charge expense

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| property | ForeignKey | oui |  | omni_property_rental.Property | property — the building or the unit |
| type | ForeignKey | oui |  | omni_property_rental.ChargeType | type  |
| date | DateField | oui |  |  | date  |
| label | CharField | non |  |  | libellé  |
| amount | DecimalField | non | 0 |  | montant  |
| supplier | ForeignKey | non |  | omni_contacts.Contact | supplier  |
| statement | ForeignKey | non |  | omni_property_rental.OwnerStatement | statement  |

## ChargeSettlement — charge settlement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| lease | ForeignKey | oui |  | omni_property_rental.Lease | lease  |
| year | PositiveSmallIntegerField | oui |  |  | year  |
| provisions | DecimalField | non | 0 |  | provisions called  |
| actual | DecimalField | non | 0 |  | actual recoverable charges  |
| balance | DecimalField | non | 0 |  | balance (+ due by the tenant)  |
| detail | JSONField | non |  |  | detail  |
| call | ForeignKey | non |  | omni_property_rental.RentCall | call  |
| state | CharField | non | draft |  | état  |

Contrainte `rental_one_settlement_per_year`.

## DepositDeduction — deposit deduction

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| lease | ForeignKey | oui |  | omni_property_rental.Lease | lease  |
| reason | CharField | oui |  |  | motif  |
| amount | DecimalField | non | 0 |  | montant  |
| item | ForeignKey | non |  | omni_property_rental.InspectionItem | item  |
| evidence | CharField | non |  |  | evidence (quote, invoice, photo)  |

## OwnerStatement — owner statement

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
| mandate | ForeignKey | oui |  | omni_property_rental.ManagementMandate | mandate  |
| period_start | DateField | oui |  |  | period start  |
| period_end | DateField | oui |  |  | period end  |
| collected | DecimalField | non | 0 |  | collected  |
| fees | DecimalField | non | 0 |  | management fees  |
| expenses | DecimalField | non | 0 |  | owner expenses  |
| net | DecimalField | non | 0 |  | net to pay  |
| paid_on | DateField | non |  |  | paid on  |
| payment_reference | CharField | non |  |  | payment reference  |
| status | CharField | non | draft |  | statut  |

Contrainte `rental_one_statement_per_period`.

Contrainte `uniq_rental_statement`.

## OwnerStatementLine — ligne de relevé

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| statement | ForeignKey | oui |  | omni_property_rental.OwnerStatement | statement  |
| kind | CharField | oui |  |  | type  |
| label | CharField | oui |  |  | libellé  |
| amount | DecimalField | non | 0 |  | amount (+ to the owner)  |
| property | ForeignKey | non |  | omni_property_rental.Property | property  |
