# Dictionnaire de données — École du dimanche

Généré depuis `models.py`.


## SchoolClass — school class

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
| min_age | PositiveIntegerField | non | 3 |  | from age  |
| max_age | PositiveIntegerField | non | 5 |  | to age  |
| room | CharField | non |  |  | room  |
| capacity | PositiveIntegerField | non | 25 |  | capacity  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `uniq_sunday_class_code`.

## Monitor — monitor

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| school_class | ForeignKey | oui |  | omni_church_sunday_school.SchoolClass | school class  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| lead | BooleanField | non | False |  | head monitor  |
| trained_on | DateField | non |  |  | trained on  |
| background_check | BooleanField | non | False |  | background check done  |

Contrainte `sunday_monitor_once`.

## Child — child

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
| birth_date | DateField | oui |  |  | birth date  |
| sex | CharField | non |  |  | sex  |
| school_class | ForeignKey | oui |  | omni_church_sunday_school.SchoolClass | school class  |
| parent | ForeignKey | non |  | omni_church.Member | parent (member)  |
| parent_name | CharField | non |  |  | parent (not a member)  |
| parent_phone | CharField | oui |  |  | parent's phone  |
| allergies | CharField | non |  |  | allergies  |
| medical_notes | TextField | non |  |  | medical notes  |
| photo_consent | BooleanField | non | False |  | photos allowed  |
| is_active | BooleanField | non | True |  | actif  |

## Pickup — pickup

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| child | ForeignKey | oui |  | omni_church_sunday_school.Child | child  |
| name | CharField | oui |  |  | nom  |
| relationship | CharField | oui |  |  | relationship  |
| phone | CharField | non |  |  | téléphone  |
| code | CharField | oui |  |  | pickup code  |
| is_active | BooleanField | non | True |  | actif  |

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
| school_class | ForeignKey | oui |  | omni_church_sunday_school.SchoolClass | school class  |
| date | DateField | oui |  |  | date  |
| lesson | CharField | oui |  |  | lesson  |
| scripture | CharField | non |  |  | bible text  |
| memory_verse | CharField | non |  |  | memory verse  |
| monitor | ForeignKey | non |  | auth.User | monitor on duty  |
| status | CharField | non | open |  | statut  |

Contrainte `sunday_session_once`.

## Presence — presence

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| session | ForeignKey | oui |  | omni_church_sunday_school.Session | session  |
| child | ForeignKey | oui |  | omni_church_sunday_school.Child | child  |
| checked_in_at | DateTimeField | oui |  |  | arrived at  |
| picked_up_by | ForeignKey | non |  | omni_church_sunday_school.Pickup | picked up by  |
| picked_up_at | DateTimeField | non |  |  | collected at  |

Contrainte `sunday_presence_once`.
