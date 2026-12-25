# Dictionnaire de données — Pêche et aquaculture

Généré depuis `models.py`.


## FishSpecies — fish species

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
| min_size_cm | DecimalField | non | 0 |  | minimum landing size (cm)  |

Contrainte `uniq_fish_species_code`.

## Unit — unit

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
| kind | CharField | non | pond |  | kind  |
| volume_m3 | DecimalField | oui |  |  | volume m3  |
| max_density_kg_m3 | DecimalField | non | 10 |  | maximum density (kg/m³)  |

Contrainte `fish_unit_code`.

## Stocking — stocking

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
| unit | ForeignKey | oui |  | omni_fishery.Unit | unit  |
| species | ForeignKey | oui |  | omni_fishery.FishSpecies | species  |
| stocked_on | DateField | oui |  |  | stocked on  |
| initial_count | PositiveIntegerField | oui |  |  | initial count  |
| initial_avg_g | DecimalField | oui |  |  | initial avg g  |
| count | PositiveIntegerField | non | 0 |  | count  |
| avg_g | DecimalField | non | 0 |  | avg g  |
| fingerling_cost | DecimalField | non | 0 |  | fingerling cost  |
| harvested_kg | DecimalField | non | 0 |  | harvested kg  |
| status | CharField | non | growing |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## FeedLog — feed log

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| stocking | ForeignKey | oui |  | omni_fishery.Stocking | stocking  |
| date | DateField | oui |  |  | date  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| quantity_kg | DecimalField | non | 0 |  | quantity kg  |
| cost | DecimalField | non | 0 |  | cost  |

## Sampling — sampling

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| stocking | ForeignKey | oui |  | omni_fishery.Stocking | stocking  |
| date | DateField | oui |  |  | date  |
| fish_weighed | PositiveIntegerField | oui |  |  | fish weighed  |
| total_g | DecimalField | oui |  |  | total g  |
| dead | PositiveIntegerField | non | 0 |  | mortality since last record  |

## WaterReading — water reading

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| unit | ForeignKey | oui |  | omni_fishery.Unit | unit  |
| at | DateTimeField | oui |  |  | at  |
| oxygen_mg_l | DecimalField | non |  |  | oxygen mg l  |
| temperature_c | DecimalField | non |  |  | temperature c  |
| ph | DecimalField | non |  |  | ph  |
| ammonia_mg_l | DecimalField | non |  |  | ammonia mg l  |
| alerts | JSONField | non |  |  | alerts  |

## Vessel — vessel

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | name  |
| registration | CharField | oui |  |  | registration no.  |
| length_m | DecimalField | oui |  |  | length m  |
| kind | CharField | non | artisanal |  | kind  |
| owner | ForeignKey | oui |  | omni_contacts.Contact | owner  |

Contrainte `fish_vessel_reg`.

## Licence — licence

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vessel | ForeignKey | oui |  | omni_fishery.Vessel | vessel  |
| number | CharField | oui |  |  | number  |
| valid_from | DateField | oui |  |  | valid from  |
| valid_to | DateField | oui |  |  | valid to  |
| gear | CharField | oui |  |  | authorised gear  |
| zone | CharField | oui |  |  | authorised zone  |
| fee | DecimalField | non | 0 |  | fee  |

## ClosedSeason — closed season

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| species | ForeignKey | non |  | omni_fishery.FishSpecies | species  |
| start | DateField | oui |  |  | start  |
| end | DateField | oui |  |  | end  |
| zone | CharField | non |  |  | zone  |

## Quota — quota

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vessel | ForeignKey | non |  | omni_fishery.Vessel | vessel  |
| species | ForeignKey | oui |  | omni_fishery.FishSpecies | species  |
| year | PositiveSmallIntegerField | oui |  |  | year  |
| tonnes | DecimalField | oui |  |  | tonnes  |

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
| vessel | ForeignKey | oui |  | omni_fishery.Vessel | vessel  |
| departed_at | DateTimeField | oui |  |  | departed at  |
| returned_at | DateTimeField | non |  |  | returned at  |
| zone | CharField | oui |  |  | zone  |
| gear | CharField | oui |  |  | gear  |
| crew | PositiveSmallIntegerField | non | 1 |  | crew  |
| fuel_cost | DecimalField | non | 0 |  | fuel cost  |
| status | CharField | non | at_sea |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Catch — catch

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| trip | ForeignKey | oui |  | omni_fishery.Trip | trip  |
| species | ForeignKey | oui |  | omni_fishery.FishSpecies | species  |
| weight_kg | DecimalField | non | 0 |  | weight kg  |
| undersized_kg | DecimalField | non | 0 |  | undersized, released  |
| sold_kg | DecimalField | non | 0 |  | sold kg  |
| revenue | DecimalField | non | 0 |  | first-sale revenue  |

## FirstSale — first sale

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| catch | ForeignKey | oui |  | omni_fishery.Catch | catch  |
| buyer | ForeignKey | oui |  | omni_contacts.Contact | buyer  |
| weight_kg | DecimalField | non | 0 |  | weight kg  |
| price_kg | DecimalField | non | 0 |  | price per kg  |
| invoice_number | CharField | non |  |  | invoice number  |
