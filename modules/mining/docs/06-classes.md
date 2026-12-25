# Dictionnaire de données — Mines et carrières

Généré depuis `models.py`.


## Title — title

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | oui |  |  | number  |
| kind | CharField | oui |  |  | kind  |
| holder | ForeignKey | oui |  | omni_contacts.Contact | holder  |
| area_ha | DecimalField | oui |  |  | area ha  |
| valid_from | DateField | oui |  |  | valid from  |
| valid_to | DateField | oui |  |  | valid to  |
| annual_cap_t | DecimalField | non |  |  | authorised annual tonnage  |

Contrainte `min_title_no`.

## Site — site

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
| title | ForeignKey | oui |  | omni_mining.Title | title  |

Contrainte `min_site_code`.

## Material — material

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
| unit | CharField | non | t |  | unit  |
| royalty_rate | DecimalField | non | 0 |  | ad valorem royalty %  |
| royalty_per_unit | DecimalField | non | 0 |  | royalty per unit  |
| price | DecimalField | non | 0 |  | list price per unit  |

Contrainte `uniq_min_material_code`.

## Explosive — explosive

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
| unit | CharField | non | kg |  | unit — kg, detonators (u), metres of cord |

Contrainte `uniq_min_explosive_code`.

## MagazineEntry — magazine entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| explosive | ForeignKey | oui |  | omni_mining.Explosive | explosive  |
| at | DateTimeField | oui |  |  | at  |
| kind | CharField | oui |  |  | kind  |
| quantity | DecimalField | non | 0 |  | quantity  |
| blast | ForeignKey | non |  | omni_mining.Blast | blast  |
| reference | CharField | non |  |  | delivery note / permit  |
| blaster | CharField | non |  |  | shot-firer (licence no.)  |

## Blast — blast

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_mining.Site | site  |
| planned_at | DateTimeField | oui |  |  | planned at  |
| holes | PositiveSmallIntegerField | non | 0 |  | holes  |
| expected_t | DecimalField | non | 0 |  | expected t  |
| blaster | CharField | oui |  |  | blaster  |
| misfires | PositiveSmallIntegerField | non | 0 |  | misfires  |
| status | CharField | non | planned |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Production — production

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_mining.Site | site  |
| date | DateField | oui |  |  | date  |
| material | ForeignKey | oui |  | omni_mining.Material | material  |
| quantity | DecimalField | non | 0 |  | quantity  |
| grade | CharField | non |  |  | grade / content  |
| shift | CharField | non |  |  | shift  |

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
| number | CharField | non |  |  | number  |
| site | ForeignKey | oui |  | omni_mining.Site | site  |
| material | ForeignKey | oui |  | omni_mining.Material | material  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| truck | CharField | oui |  |  | truck plate  |
| axles | PositiveSmallIntegerField | non | 3 |  | axles  |
| gross_t | DecimalField | oui |  |  | gross t  |
| tare_t | DecimalField | oui |  |  | tare t  |
| net_t | DecimalField | non | 0 |  | net t  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| amount | DecimalField | non | 0 |  | amount  |
| royalty | DecimalField | non | 0 |  | royalty  |
| invoice_number | CharField | non |  |  | invoice number  |
| at | DateTimeField | non |  |  | at  |

## EnvReading — env reading

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_mining.Site | site  |
| at | DateTimeField | oui |  |  | at  |
| parameter | CharField | oui |  |  | parameter  |
| value | DecimalField | oui |  |  | value  |
| exceeds | BooleanField | non | False |  | exceeds  |
