# Dictionnaire de données — Musée

Généré depuis `models.py`.


## Location — location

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
| parent | ForeignKey | non |  | omni_museum.Location | parent  |
| kind | CharField | non | storage |  | kind  |
| climate_controlled | BooleanField | non | False |  | climate controlled  |

Contrainte `mus_location_code`.

## ObjectName — object name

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

Contrainte `uniq_mus_objectname_code`.

## Entry — entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | entry number  |
| depositor | ForeignKey | oui |  | omni_contacts.Contact | depositor  |
| date | DateField | oui |  |  | entry date  |
| reason | CharField | oui |  |  | reason  |
| description | TextField | oui |  |  | summary description  |
| return_by | DateField | non |  |  | to return by  |

## MuseumObject — museum object

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| inventory_number | CharField | non |  |  | inventory number  |
| entry | ForeignKey | non |  | omni_museum.Entry | entry  |
| object_name | ForeignKey | oui |  | omni_museum.ObjectName | object name  |
| title | CharField | oui |  |  | titre  |
| description | TextField | non |  |  | description  |
| maker | CharField | non |  |  | maker / culture  |
| production_date | CharField | non |  |  | date of production  |
| production_place | CharField | non |  |  | place of production  |
| materials | CharField | non |  |  | materials and techniques  |
| dimensions | CharField | non |  |  | dimensions  |
| acquisition_method | CharField | non |  |  | acquisition method  |
| acquired_on | DateField | non |  |  | acquired on  |
| acquisition_price | DecimalField | non | 0 |  | acquisition price  |
| provenance | TextField | non |  |  | provenance (history of ownership)  |
| legal_title_checked | BooleanField | non | False |  | legal title and export papers checked  |
| sensitive | BooleanField | non | False |  | sacred or sensitive object (restricted display)  |
| location | ForeignKey | non |  | omni_museum.Location | location  |
| insured_value | DecimalField | non | 0 |  | insurance value  |
| published | BooleanField | non | False |  | in the online catalogue  |
| status | CharField | non | entered |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Movement — movement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| obj | ForeignKey | oui |  | omni_museum.MuseumObject | obj  |
| from_location | ForeignKey | non |  | omni_museum.Location | from location  |
| to_location | ForeignKey | oui |  | omni_museum.Location | to location  |
| moved_at | DateTimeField | oui |  |  | moved at  |
| reason | CharField | oui |  |  | reason  |

## ConditionCheck — condition check

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| obj | ForeignKey | oui |  | omni_museum.MuseumObject | obj  |
| date | DateField | oui |  |  | date  |
| condition | CharField | oui |  |  | condition  |
| notes | TextField | non |  |  | notes  |
| treatment_needed | BooleanField | non | False |  | treatment needed  |

## Treatment — treatment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| obj | ForeignKey | oui |  | omni_museum.MuseumObject | obj  |
| conservator | CharField | oui |  |  | conservator  |
| start | DateField | oui |  |  | start  |
| end | DateField | non |  |  | end  |
| description | TextField | oui |  |  | description  |
| cost | DecimalField | non | 0 |  | cost  |

## Loan — loan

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
| direction | CharField | oui |  |  | direction  |
| partner | ForeignKey | oui |  | omni_contacts.Contact | partner  |
| purpose | CharField | oui |  |  | purpose / exhibition  |
| start | DateField | oui |  |  | start  |
| end | DateField | oui |  |  | end  |
| insurance_reference | CharField | non |  |  | insurance (nail to nail)  |
| agreement_signed | BooleanField | non | False |  | agreement signed  |
| status | CharField | non | requested |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Exhibition — exhibition

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| title | CharField | oui |  |  | title  |
| start | DateField | oui |  |  | start  |
| end | DateField | oui |  |  | end  |
| location | ForeignKey | oui |  | omni_museum.Location | location  |
| curator | CharField | non |  |  | curator  |
