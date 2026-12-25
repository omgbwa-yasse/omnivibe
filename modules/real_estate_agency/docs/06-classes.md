# Dictionnaire de données — Agence immobilière

Généré depuis `models.py`.


## Mandate — mandate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| owner | ForeignKey | oui |  | omni_contacts.Contact | principal (owner)  |
| kind | CharField | non | sale |  | type  |
| exclusive | BooleanField | non | False |  | exclusive  |
| start_date | DateField | oui |  |  | start  |
| end_date | DateField | oui |  |  | end  |
| asking_price | DecimalField | non | 0 |  | asking price  |
| currency | CharField | non | XAF |  | devise  |
| commission_rate | DecimalField | non | 5 |  | commission %  |
| commission_fixed | DecimalField | non | 0 |  | fixed commission  |
| commission_payer | CharField | non | owner |  | commission paid by  |
| contract | ForeignKey | non |  | omni_contracts.Contract | signed contract (module 76)  |
| agent | ForeignKey | non |  | auth.User | agent  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | reason  |
| activated_at | DateTimeField | non |  |  | activated at  |

Contrainte `uniq_rea_mandate`.

Contrainte `rea_mandate_dates`.

## Listing — listing

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| mandate | OneToOneField | oui |  | omni_real_estate_agency.Mandate | mandate  |
| title | CharField | oui |  |  | titre  |
| property_type | CharField | non | apartment |  | property type  |
| address | CharField | non |  |  | adresse  |
| city | CharField | oui |  |  | ville  |
| district | CharField | non |  |  | district  |
| surface | DecimalField | non |  |  | surface m²  |
| land_surface | DecimalField | non |  |  | land m²  |
| rooms | PositiveSmallIntegerField | non |  |  | rooms  |
| price | DecimalField | non | 0 |  | advertised price  |
| title_deed | CharField | non |  |  | title deed reference  |
| description | TextField | non |  |  | description  |
| published | BooleanField | non | False |  | published  |

## Lead — lead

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
| kind | CharField | non | sale |  | type  |
| property_type | CharField | non |  |  | property type  |
| city | CharField | non |  |  | ville  |
| budget_max | DecimalField | non | 0 |  | maximum budget  |
| rooms_min | PositiveSmallIntegerField | non | 0 |  | minimum rooms  |
| notes | TextField | non |  |  | notes  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | reason  |

## Visit — visit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| listing | ForeignKey | oui |  | omni_real_estate_agency.Listing | listing  |
| visitor | ForeignKey | oui |  | omni_contacts.Contact | visitor  |
| agent | ForeignKey | non |  | auth.User | agent  |
| scheduled_at | DateTimeField | oui |  |  | scheduled at  |
| interest | PositiveSmallIntegerField | non | 0 |  | interest (0–5)  |
| feedback | TextField | non |  |  | feedback  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | reason  |

## Offer — offer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| listing | ForeignKey | oui |  | omni_real_estate_agency.Listing | listing  |
| buyer | ForeignKey | oui |  | omni_contacts.Contact | buyer  |
| amount | DecimalField | non | 0 |  | amount  |
| conditions | TextField | non |  |  | conditions (financing…)  |
| valid_until | DateField | non |  |  | valid until  |
| status | CharField | non | submitted |  | statut  |
| status_reason | TextField | non |  |  | reason  |

Contrainte `rea_offer_positive`.

## Deal — deal

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| offer | OneToOneField | oui |  | omni_real_estate_agency.Offer | offer  |
| price | DecimalField | non | 0 |  | price  |
| commission | DecimalField | non | 0 |  | commission  |
| notary | ForeignKey | non |  | omni_contacts.Contact | notary  |
| deed_date | DateField | non |  |  | deed date  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | signed |  | statut  |
| status_reason | TextField | non |  |  | reason  |

## AgentCommission — agent commission

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| deal | ForeignKey | oui |  | omni_real_estate_agency.Deal | deal  |
| agent | ForeignKey | oui |  | auth.User | agent  |
| rate | DecimalField | oui |  |  | share %  |
| amount | DecimalField | non | 0 |  | amount  |
| paid | BooleanField | non | False |  | paid  |
