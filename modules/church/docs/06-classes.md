# Dictionnaire de données — Église

Généré depuis `models.py`.


## GroupKind — group kind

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

Contrainte `uniq_church_group_kind_code`.

## SacramentType — sacrament type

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
| once | BooleanField | non | True |  | received only once  |
| prefix | CharField | non |  |  | register prefix  |

Contrainte `uniq_church_sacrament_type_code`.

## ServiceType — service type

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

Contrainte `uniq_church_service_type_code`.

## Fund — fund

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
| is_tithe | BooleanField | non | False |  | tithe  |
| account_code | CharField | non |  |  | compte comptable  |

Contrainte `uniq_church_fund_code`.

## Household — household

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | nom  |
| address | CharField | non |  |  | adresse  |
| phone | CharField | non |  |  | téléphone  |

## Member — member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | member number  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | person  |
| household | ForeignKey | non |  | omni_church.Household | household  |
| household_role | CharField | non | other |  | role in the household  |
| sex | CharField | non |  |  | sex  |
| birth_date | DateField | non |  |  | birth date  |
| first_visit | DateField | non |  |  | first visit  |
| joined_on | DateField | non |  |  | member since  |
| previous_church | CharField | non |  |  | previous church  |
| occupation | CharField | non |  |  | occupation  |
| skills | CharField | non |  |  | gifts and skills  |
| status | CharField | non | visitor |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `church_member_number`.

## Group — group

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
| kind | ForeignKey | oui |  | omni_church.GroupKind | kind  |
| leader | ForeignKey | non |  | omni_church.Member | leader  |
| meeting | CharField | non |  |  | meeting day and place  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `uniq_church_group_code`.

## GroupMembership — group membership

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| group | ForeignKey | oui |  | omni_church.Group | group  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| role | CharField | non | Membre |  | role  |
| joined_on | DateField | oui |  |  | joined on  |
| left_on | DateField | non |  |  | left on  |

Contrainte `church_group_member_open`.

## SacramentRecord — sacrament record

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | register number  |
| type | ForeignKey | oui |  | omni_church.SacramentType | type  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| spouse | ForeignKey | non |  | omni_church.Member | spouse (marriage)  |
| date | DateField | oui |  |  | date  |
| place | CharField | non |  |  | place  |
| officiant | CharField | oui |  |  | officiant  |
| witnesses | CharField | non |  |  | witnesses / godparents  |
| notes | TextField | non |  |  | notes  |

## Service — service

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| type | ForeignKey | oui |  | omni_church.ServiceType | type  |
| date | DateField | oui |  |  | date  |
| theme | CharField | non |  |  | theme / text  |
| preacher | CharField | non |  |  | preacher  |
| men | PositiveIntegerField | non | 0 |  | men  |
| women | PositiveIntegerField | non | 0 |  | women  |
| children | PositiveIntegerField | non | 0 |  | children  |
| visitors | PositiveIntegerField | non | 0 |  | first-time visitors  |
| collected | DecimalField | non | 0 |  | collected  |

## Attendance — attendance

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| service | ForeignKey | oui |  | omni_church.Service | service  |
| member | ForeignKey | oui |  | omni_church.Member | member  |

Contrainte `church_attendance_once`.

## Contribution — contribution

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | receipt number  |
| member | ForeignKey | non |  | omni_church.Member | giver (empty = anonymous)  |
| fund | ForeignKey | oui |  | omni_church.Fund | fund  |
| service | ForeignKey | non |  | omni_church.Service | service  |
| pledge | ForeignKey | non |  | omni_church.Pledge | pledge  |
| campaign | ForeignKey | non |  | omni_church.Campaign | campaign  |
| posted_ref | CharField | non |  |  | accounting entry  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| currency | CharField | non | XAF |  | devise  |
| method | CharField | non | cash |  | method  |
| reference | CharField | non |  |  | référence  |
| status | CharField | non | recorded |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `church_gift_positive`.

## Pledge — pledge

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| fund | ForeignKey | oui |  | omni_church.Fund | fund  |
| amount | DecimalField | non | 0 |  | amount promised  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | until  |
| paid | DecimalField | non | 0 |  | paid  |

## PastoralVisit — pastoral visit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| date | DateField | oui |  |  | date  |
| visitor | ForeignKey | non |  | auth.User | visited by  |
| reason | CharField | oui |  |  | motif — Illness, bereavement, new member, absence, counselling… |
| notes | TextField | non |  |  | confidential notes  |
| follow_up | DateField | non |  |  | follow-up on  |

## PrayerRequest — prayer request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | non |  | omni_church.Member | member  |
| requester | CharField | non |  |  | requester  |
| subject | TextField | oui |  |  | objet  |
| confidential | BooleanField | non | False |  | pastors only  |
| date | DateField | oui |  |  | date  |
| testimony | TextField | non |  |  | testimony  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## Intercession — intercession

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| prayer | ForeignKey | oui |  | omni_church.PrayerRequest | prayer  |
| intercessor | ForeignKey | oui |  | omni_church.Member | intercessor  |
| since | DateField | oui |  |  | since  |

## IntegrationPath — integration path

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
| is_default | BooleanField | non | False |  | given to every new visitor  |

Contrainte `uniq_church_integration_path_code`.

## IntegrationStep — integration step

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| path | ForeignKey | oui |  | omni_church.IntegrationPath | path  |
| order | PositiveIntegerField | non | 1 |  | order  |
| name | CharField | oui |  |  | step  |
| days_after | PositiveIntegerField | non | 7 |  | due days after the start  |

## Enrollment — enrollment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| path | ForeignKey | oui |  | omni_church.IntegrationPath | path  |
| started_on | DateField | oui |  |  | started on  |
| mentor | ForeignKey | non |  | auth.User | follow-up by  |
| status | CharField | non | running |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## StepProgress — step progress

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| enrollment | ForeignKey | oui |  | omni_church.Enrollment | enrollment  |
| step | ForeignKey | oui |  | omni_church.IntegrationStep | step  |
| due_on | DateField | oui |  |  | échéance  |
| done_on | DateField | non |  |  | done on  |
| notes | CharField | non |  |  | notes  |

Contrainte `church_step_once`.

## FollowUp — follow up

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| date | DateField | oui |  |  | date  |
| channel | CharField | non | call |  | canal  |
| by | ForeignKey | non |  | auth.User | by  |
| notes | TextField | non |  |  | notes  |
| next_on | DateField | non |  |  | next contact on  |

## CellReport — cell report

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| group | ForeignKey | oui |  | omni_church.Group | group  |
| date | DateField | oui |  |  | date  |
| topic | CharField | non |  |  | topic / guide of the week  |
| present | PositiveIntegerField | non | 0 |  | members present  |
| guests | PositiveIntegerField | non | 0 |  | guests  |
| decisions | PositiveIntegerField | non | 0 |  | decisions for Christ  |
| offering | DecimalField | non | 0 |  | offering  |
| notes | TextField | non |  |  | notes  |

Contrainte `church_cell_report_once`.

## Oikos — oikos

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| name | CharField | oui |  |  | nom  |
| phone | CharField | non |  |  | téléphone  |
| relationship | CharField | non |  |  | relationship  |
| stage | CharField | non | praying |  | stage  |

## ServiceItem — service item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| service | ForeignKey | oui |  | omni_church.Service | service  |
| order | PositiveIntegerField | non | 1 |  | order  |
| kind | CharField | oui |  |  | type  |
| title | CharField | non |  |  | title / content  |
| leader | CharField | non |  |  | led by  |
| minutes | PositiveIntegerField | non | 10 |  | minutes  |

## Sermon — sermon

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| service | ForeignKey | non |  | omni_church.Service | service  |
| date | DateField | oui |  |  | date  |
| preacher | CharField | oui |  |  | preacher  |
| title | CharField | oui |  |  | titre  |
| series | CharField | non |  |  | series  |
| scripture | CharField | oui |  |  | bible texts  |
| summary | TextField | non |  |  | résumé  |
| media_url | CharField | non |  |  | audio / video link  |

## Appointment — appointment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| pastor | ForeignKey | oui |  | auth.User | pastor  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| starts_at | DateTimeField | oui |  |  | date and time  |
| minutes | PositiveIntegerField | non | 30 |  | duration (minutes)  |
| place | CharField | non |  |  | place  |
| reason | CharField | oui |  |  | motif  |
| status | CharField | non | booked |  | statut  |

## CounselingNote — counseling note

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| appointment | ForeignKey | non |  | omni_church.Appointment | appointment  |
| date | DateField | oui |  |  | date  |
| notes | TextField | oui |  |  | confidential notes  |

## Campaign — campaign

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
| fund | ForeignKey | oui |  | omni_church.Fund | fund  |
| goal | DecimalField | non | 0 |  | goal  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | until  |
| raised | DecimalField | non | 0 |  | raised  |
| status | CharField | non | open |  | statut  |

Contrainte `uniq_church_campaign_code`.

## ChurchTransfer — church transfer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| to_entity_id | PositiveIntegerField | oui |  |  | church of destination  |
| to_member_ref | CharField | oui |  |  | record in the new church  |
| date | DateField | oui |  |  | date  |
| letter | TextField | non |  |  | letter of recommendation  |

## Testimony — testimony

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | non |  | omni_church.Member | member  |
| author | CharField | non |  |  | author  |
| title | CharField | oui |  |  | titre  |
| text | TextField | oui |  |  | testimony  |
| date | DateField | oui |  |  | date  |
| status | CharField | non | submitted |  | statut  |
| status_reason | TextField | non |  |  | motif  |
