# Dictionnaire de données — Workplaces

Généré depuis `models.py`.


## WorkplaceCategory — space category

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
| icon | CharField | non |  |  | icon  |
| color | CharField | non | #3b82f6 |  | colour  |

Contrainte `uniq_wp_category_code`.

## WorkplaceTemplate — space template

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
| description | TextField | non |  |  | description  |
| category | ForeignKey | non |  | omni_workplaces.WorkplaceCategory | catégorie  |
| folders | JSONField | non |  |  | folders created — ["Documents", "Comptes rendus", "Livrables/Version finale"] |
| default_role | CharField | non | contributor |  | role of new members  |
| max_members | PositiveIntegerField | non |  |  | maximum members  |
| max_storage_mb | PositiveIntegerField | non |  |  | storage (MB)  |
| usage_count | PositiveIntegerField | non | 0 |  | times used  |

Contrainte `uniq_wp_template_code`.

## Workplace — workplace

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | code  |
| name | CharField | oui |  |  | nom  |
| description | TextField | non |  |  | description and goals  |
| category | ForeignKey | non |  | omni_workplaces.WorkplaceCategory | catégorie  |
| template | ForeignKey | non |  | omni_workplaces.WorkplaceTemplate | template  |
| icon | CharField | non |  |  | icon  |
| color | CharField | non | #3b82f6 |  | colour  |
| visibility | CharField | non | private |  | visibility  |
| allow_external_sharing | BooleanField | non | False |  | external share links allowed  |
| default_role | CharField | non | contributor |  | role of new members  |
| max_members | PositiveIntegerField | non |  |  | maximum members — Empty = the module setting |
| max_storage_mb | PositiveIntegerField | non |  |  | storage (MB) — Empty = the module setting |
| storage_used | PositiveBigIntegerField | non | 0 |  | storage used (bytes)  |
| start_date | DateField | non |  |  | start  |
| end_date | DateField | non |  |  | planned end  |
| owner | ForeignKey | non |  | auth.User | owner  |
| status | CharField | non | active |  | statut  |
| status_reason | CharField | non |  |  | reason  |
| suspended_at | DateTimeField | non |  |  | suspended at  |
| closed_at | DateTimeField | non |  |  | closed at  |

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
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| user | ForeignKey | oui |  | auth.User | person  |
| role | CharField | non | contributor |  | role  |
| can_invite | BooleanField | non |  |  | may invite — Empty = according to the role |
| can_share | BooleanField | non |  |  | may share outside — Empty = according to the role |
| can_delete | BooleanField | non |  |  | may delete documents — Empty = according to the role |
| notify_new_content | BooleanField | non | True |  | notify new content  |
| notify_mentions | BooleanField | non | True |  | notify mentions  |
| joined_at | DateTimeField | non |  |  | joined at  |
| last_activity_at | DateTimeField | non |  |  | last activity  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `wp_member_unique`.

## Group — groupe

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| name | CharField | oui |  |  | nom  |
| description | TextField | non |  |  | description  |
| role | CharField | non | contributor |  | role given  |

## GroupMember — group member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| group | ForeignKey | oui |  | omni_workplaces.Group | groupe  |
| member | ForeignKey | oui |  | omni_workplaces.Member | member  |

Contrainte `wp_group_member_unique`.

## Invitation — invitation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| user | ForeignKey | non |  | auth.User | person invited  |
| email | CharField | non |  |  | e-mail  |
| role | CharField | non | contributor |  | proposed role  |
| message | TextField | non |  |  | message  |
| token_hash | CharField | non |  |  | token hash  |
| expires_at | DateTimeField | non |  |  | expires at  |
| status | CharField | non | pending |  | statut  |
| status_reason | CharField | non |  |  | reason  |
| answered_at | DateTimeField | non |  |  | answered at  |

## MembershipRequest — membership request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| user | ForeignKey | non |  | auth.User | person  |
| message | TextField | non |  |  | message  |
| status | CharField | non | pending |  | statut  |
| status_reason | CharField | non |  |  | reason  |
| reviewed_at | DateTimeField | non |  |  | reviewed at  |

## Folder — folder

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| parent | ForeignKey | non |  | omni_workplaces.Folder | parent folder  |
| name | CharField | oui |  |  | nom  |
| restricted | BooleanField | non | False |  | restricted — Only the people and groups granted see it (RG10) |

## Document — document

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| folder | ForeignKey | non |  | omni_workplaces.Folder | folder  |
| name | CharField | oui |  |  | nom  |
| description | TextField | non |  |  | description  |
| file | FileField | oui |  |  | fichier  |
| mime_type | CharField | non |  |  | type  |
| size | PositiveBigIntegerField | non | 0 |  | size (bytes)  |
| sha256 | CharField | non |  |  | SHA-256  |
| version | PositiveIntegerField | non | 1 |  | version  |
| previous | ForeignKey | non |  | omni_workplaces.Document | replaces  |
| is_current | BooleanField | non | True |  | current version  |
| locked_by | ForeignKey | non |  | auth.User | being edited by  |
| locked_at | DateTimeField | non |  |  | locked at  |
| restricted | BooleanField | non | False |  | restricted  |
| downloads | PositiveIntegerField | non | 0 |  | downloads  |

## NodePermission — access right

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| folder | ForeignKey | non |  | omni_workplaces.Folder | folder  |
| document | ForeignKey | non |  | omni_workplaces.Document | document  |
| member | ForeignKey | non |  | omni_workplaces.Member | member  |
| group | ForeignKey | non |  | omni_workplaces.Group | groupe  |
| can_edit | BooleanField | non | False |  | may edit  |
| can_delete | BooleanField | non | False |  | may delete  |
| can_share | BooleanField | non | False |  | may share  |

## ShareLink — share link

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| document | ForeignKey | oui |  | omni_workplaces.Document | document  |
| label | CharField | non |  |  | libellé  |
| can_download | BooleanField | non | True |  | download allowed  |
| token_hash | CharField | oui |  |  | token hash  |
| expires_at | DateTimeField | oui |  |  | expires at  |
| revoked_at | DateTimeField | non |  |  | revoked at  |
| uses | PositiveIntegerField | non | 0 |  | uses  |

## Bookmark — bookmark

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| user | ForeignKey | oui |  | auth.User | person  |
| document | ForeignKey | non |  | omni_workplaces.Document | document  |
| folder | ForeignKey | non |  | omni_workplaces.Folder | folder  |
| note | CharField | non |  |  | note  |

## SavedSearch — saved search

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| user | ForeignKey | oui |  | auth.User | person  |
| name | CharField | oui |  |  | nom  |
| query | CharField | oui |  |  | search  |

## Activity — activity

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| user | ForeignKey | non |  | auth.User | by  |
| kind | CharField | oui |  |  | type  |
| subject_type | CharField | non |  |  | on (type)  |
| subject_id | CharField | non |  |  | on (id)  |
| description | CharField | non |  |  | description  |
| at | DateTimeField | non |  |  | at  |

## Conversation — conversation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| kind | CharField | non | channel |  | type  |
| name | CharField | non |  |  | nom  |
| description | CharField | non |  |  | description  |

## Participant — participant

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| conversation | ForeignKey | oui |  | omni_workplaces.Conversation | conversation  |
| user | ForeignKey | oui |  | auth.User | person  |
| last_read_at | DateTimeField | non |  |  | last read  |

Contrainte `wp_participant_unique`.

## Message — message

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| conversation | ForeignKey | oui |  | omni_workplaces.Conversation | conversation  |
| author | ForeignKey | non |  | auth.User | author  |
| body | TextField | oui |  |  | message  |
| attachment | FileField | non |  |  | attachment  |
| mentions | JSONField | non |  |  | mentions  |
| edited_at | DateTimeField | non |  |  | edited at  |

## Topic — forum topic

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| title | CharField | oui |  |  | titre  |
| body | TextField | non |  |  | text  |
| author | ForeignKey | non |  | auth.User | author  |
| is_pinned | BooleanField | non | False |  | pinned  |
| is_locked | BooleanField | non | False |  | locked  |

## TopicPost — reply

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| topic | ForeignKey | oui |  | omni_workplaces.Topic | topic  |
| author | ForeignKey | non |  | auth.User | author  |
| body | TextField | oui |  |  | text  |

## Post — news

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| workplace | ForeignKey | oui |  | omni_workplaces.Workplace | workplace  |
| title | CharField | oui |  |  | titre  |
| body | TextField | oui |  |  | text  |
| author | ForeignKey | non |  | auth.User | author  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | reason  |
| published_at | DateTimeField | non |  |  | published at  |
