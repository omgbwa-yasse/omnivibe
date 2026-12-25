# Dictionnaire de données — Exploitation agricole

Généré depuis `models.py`.


## Plot — plot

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
| area_ha | DecimalField | oui |  |  | area (ha)  |
| soil | CharField | non |  |  | soil type  |
| irrigated | BooleanField | non | False |  | irrigated  |
| tenure | CharField | non | owned |  | tenure  |
| geometry | JSONField | non |  |  | boundary (GeoJSON)  |
| organic | BooleanField | non | False |  | certified organic  |

Contrainte `farm_plot_code`.

## Crop — crop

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
| family | CharField | non |  |  | botanical family — Used by the rotation rule (e.g. Solanaceae) |
| unit | CharField | non | kg |  | harvest unit  |
| perennial | BooleanField | non | False |  | perennial  |

Contrainte `uniq_farm_crop_code`.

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
| code | CharField | oui |  |  | code  |
| name | CharField | oui |  |  | name  |
| start | DateField | oui |  |  | start  |
| end | DateField | oui |  |  | end  |

Contrainte `farm_season_code`.

## CropCycle — crop cycle

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| plot | ForeignKey | oui |  | omni_farming.Plot | plot  |
| season | ForeignKey | oui |  | omni_farming.Season | season  |
| crop | ForeignKey | oui |  | omni_farming.Crop | crop  |
| variety | CharField | non |  |  | variety  |
| area_ha | DecimalField | oui |  |  | area sown (ha)  |
| expected_yield | DecimalField | non | 0 |  | expected yield per ha  |
| sown_on | DateField | non |  |  | sown on  |
| harvested_on | DateField | non |  |  | harvested on  |
| status | CharField | non | planned |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## OperationType — operation type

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
| kind | CharField | non | other |  | kind  |

Contrainte `uniq_farm_optype_code`.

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
| cycle | ForeignKey | oui |  | omni_farming.CropCycle | cycle  |
| type | ForeignKey | oui |  | omni_farming.OperationType | type  |
| date | DateField | oui |  |  | date  |
| labour_hours | DecimalField | non | 0 |  | labour hours  |
| labour_cost | DecimalField | non | 0 |  | labour cost  |
| machine_cost | DecimalField | non | 0 |  | machinery cost  |
| operator | CharField | non |  |  | operator / certificate no.  |
| weather | CharField | non |  |  | weather  |
| notes | TextField | non |  |  | notes  |

## InputUse — input use

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| operation | ForeignKey | oui |  | omni_farming.Operation | operation  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| quantity | DecimalField | non | 0 |  | quantity  |
| unit_cost | DecimalField | non | 0 |  | unit cost  |
| preharvest_days | PositiveSmallIntegerField | non | 0 |  | pre-harvest interval (days)  |
| reentry_hours | PositiveSmallIntegerField | non | 0 |  | re-entry interval (hours)  |
| organic_allowed | BooleanField | non | True |  | allowed in organic farming  |

## HarvestLot — harvest lot

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | lot number  |
| cycle | ForeignKey | oui |  | omni_farming.CropCycle | cycle  |
| date | DateField | oui |  |  | date  |
| quantity | DecimalField | non | 0 |  | quantity  |
| grade | CharField | non |  |  | grade  |
| moisture | DecimalField | non |  |  | moisture %  |
| product | ForeignKey | non |  | omni_products.Product | product — Put into stock as this product |
| sold | DecimalField | non | 0 |  | sold  |
| revenue | DecimalField | non | 0 |  | revenue  |

## LotSale — lot sale

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| lot | ForeignKey | oui |  | omni_farming.HarvestLot | lot  |
| buyer | ForeignKey | oui |  | omni_contacts.Contact | buyer  |
| quantity | DecimalField | non | 0 |  | quantity  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| invoice_number | CharField | non |  |  | invoice number  |
