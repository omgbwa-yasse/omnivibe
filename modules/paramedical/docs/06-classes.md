# Dictionnaire de données — Cabinet paramédical

Généré depuis `models.py`.


## Discipline — discipline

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
| session_price | DecimalField | non | 0 |  | price of a session  |
| session_minutes | PositiveSmallIntegerField | non | 45 |  | session length (minutes)  |

Contrainte `para_discipline_code`.

## ClientFile — client file

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | person  |
| discipline | ForeignKey | oui |  | omni_paramedical.Discipline | discipline  |
| referred_by | CharField | non |  |  | referred by  |
| goals | TextField | non |  |  | goals  |
| notes | TextField | non |  |  | confidential notes  |
| opened_on | DateField | oui |  |  | opened on  |
| closed_on | DateField | non |  |  | closed on  |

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
| file | ForeignKey | oui |  | omni_paramedical.ClientFile | file  |
| sessions | PositiveSmallIntegerField | oui |  |  | sessions included  |
| used | PositiveSmallIntegerField | non | 0 |  | sessions used  |
| price | DecimalField | non | 0 |  | package price  |
| valid_until | DateField | non |  |  | valable jusqu'au  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |

## Session — session

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| file | ForeignKey | oui |  | omni_paramedical.ClientFile | file  |
| starts_at | DateTimeField | oui |  |  | starts at  |
| practitioner | ForeignKey | non |  | auth.User | practitioner  |
| report | TextField | non |  |  | session report  |
| package | ForeignKey | non |  | omni_paramedical.Package | package  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
