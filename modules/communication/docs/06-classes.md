# Dictionnaire de données — Communication

Généré depuis `models.py`.


## InboxChannel — inbox channel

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
| kind | CharField | non | email |  | type  |
| address | CharField | non |  |  | address or number  |
| token | CharField | non |  |  | webhook key  |
| default_assignee | ForeignKey | non |  | auth.User | default agent  |
| auto_lead | BooleanField | non | True |  | create a CRM lead for an unknown sender  |
| first_response_minutes | PositiveIntegerField | non | 0 |  | first response within (minutes) — 0 = module setting P02 |
| signature | TextField | non |  |  | signature  |

Contrainte `com_channel_code`.

## ChannelAgent — channel agent

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| channel | ForeignKey | oui |  | omni_communication.InboxChannel | canal  |
| user | ForeignKey | oui |  | auth.User | agent  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `com_channel_agent`.

## CannedResponse — canned response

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
| shortcut | SlugField | oui |  |  | shortcut  |
| body | TextField | oui |  |  | text — Variables: {{ name }}, {{ agent }}, {{ entity }} |
| channel_kind | CharField | non |  |  | for channel  |

Contrainte `com_canned_code`.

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
| number | CharField | non |  |  | numéro  |
| channel | ForeignKey | oui |  | omni_communication.InboxChannel | canal  |
| subject | CharField | non |  |  | objet  |
| customer_name | CharField | non |  |  | customer  |
| customer_address | CharField | oui |  |  | customer address  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| lead | ForeignKey | non |  | omni_crm.Lead | lead  |
| opportunity | ForeignKey | non |  | omni_crm.Opportunity | opportunity  |
| assignee | ForeignKey | non |  | auth.User | agent  |
| priority | PositiveSmallIntegerField | non | 1 |  | priorité  |
| tags | JSONField | non |  |  | étiquettes  |
| last_message_at | DateTimeField | non |  |  | last message  |
| last_inbound_at | DateTimeField | non |  |  | last customer message  |
| first_response_at | DateTimeField | non |  |  | first response at  |
| response_due_at | DateTimeField | non |  |  | answer before  |
| is_overdue | BooleanField | non | False |  | late  |
| unread | PositiveIntegerField | non | 0 |  | unread  |
| resolved_at | DateTimeField | non |  |  | resolved at  |
| satisfaction | PositiveSmallIntegerField | non |  |  | satisfaction (1-5)  |
| status | CharField | non | open |  | statut  |
| status_reason | CharField | non |  |  | motif  |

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
| conversation | ForeignKey | oui |  | omni_communication.Conversation | conversation  |
| direction | CharField | oui |  |  | sens  |
| author | ForeignKey | non |  | auth.User | author  |
| body | TextField | oui |  |  | message  |
| attachment_url | CharField | non |  |  | attachment  |
| external_id | CharField | non |  |  | external id  |
| delivery | CharField | non |  |  | delivery  |
| error | CharField | non |  |  | error  |

Contrainte `com_message_external`.

## MediaContact — media contact

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | journalist  |
| outlet | CharField | oui |  |  | media outlet  |
| media_type | CharField | non | press |  | media type  |
| beat | CharField | non |  |  | topics covered  |
| lists | CharField | non |  |  | press lists — Codes separated by commas, e.g. economie,tech |
| is_active | BooleanField | non | True |  | actif  |

## PressRelease — press release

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
| title | CharField | oui |  |  | titre  |
| summary | TextField | non |  |  | résumé  |
| body | TextField | oui |  |  | text  |
| embargo_until | DateTimeField | non |  |  | embargo until  |
| press_list | CharField | non |  |  | press list — Code of the media contacts' list; empty = every active contact |
| spokesperson | ForeignKey | non |  | auth.User | spokesperson  |
| author | ForeignKey | non |  | auth.User | author  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |
| approved_at | DateTimeField | non |  |  | approved at  |
| published_at | DateTimeField | non |  |  | published at  |
| link | CharField | non |  |  | lien  |
| sent_count | PositiveIntegerField | non | 0 |  | sent to  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## PressDistribution — press distribution

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| release | ForeignKey | oui |  | omni_communication.PressRelease | press release  |
| media_contact | ForeignKey | oui |  | omni_communication.MediaContact | journalist  |
| email | CharField | oui |  |  | courriel  |
| sent_at | DateTimeField | non |  |  | sent at  |
| error | CharField | non |  |  | error  |

Contrainte `com_distribution_once`.

## MediaCoverage — media coverage

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| release | ForeignKey | non |  | omni_communication.PressRelease | press release  |
| outlet | CharField | oui |  |  | media outlet  |
| title | CharField | oui |  |  | titre  |
| url | CharField | non |  |  | lien  |
| published_on | DateField | oui |  |  | published on  |
| tone | CharField | non | neutral |  | tone  |
| reach | PositiveIntegerField | non | 0 |  | estimated audience  |
| ad_value | DecimalField | non | 0 |  | advertising value equivalent  |

## Announcement — announcement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| title | CharField | oui |  |  | titre  |
| body | TextField | oui |  |  | text  |
| audience_units | JSONField | non |  |  | units — Unit ids; empty = the whole entity |
| publish_from | DateTimeField | non |  |  | visible from  |
| publish_until | DateTimeField | non |  |  | visible until  |
| pinned | BooleanField | non | False |  | pinned  |
| requires_ack | BooleanField | non | False |  | read receipt required  |
| author | ForeignKey | non |  | auth.User | author  |
| published_at | DateTimeField | non |  |  | published at  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## AnnouncementRead — announcement read

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| announcement | ForeignKey | oui |  | omni_communication.Announcement | announcement  |
| user | ForeignKey | oui |  | auth.User | reader  |
| acknowledged | BooleanField | non | False |  | acknowledged  |

Contrainte `com_read_once`.

## BrandAsset — brand asset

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
| kind | CharField | non | logo |  | type  |
| file_url | CharField | non |  |  | fichier  |
| value | CharField | non |  |  | value — e.g. #0B5FFF or Inter Bold |
| tags | CharField | non |  |  | étiquettes  |
| rights | CharField | non |  |  | usage rights  |
| credit | CharField | non |  |  | crédit  |
| rights_until | DateField | non |  |  | rights valid until  |

Contrainte `com_asset_code`.

## CommunicationPlan — communication plan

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
| year | PositiveSmallIntegerField | oui |  |  | year  |
| objective | TextField | non |  |  | objectives  |
| audiences | TextField | non |  |  | target audiences  |
| key_messages | TextField | non |  |  | key messages  |
| budget | DecimalField | non | 0 |  | budget  |
| owner | ForeignKey | non |  | auth.User | owner  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## PlanAction — plan action

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| plan | ForeignKey | oui |  | omni_communication.CommunicationPlan | plan  |
| title | CharField | oui |  |  | action  |
| channel | CharField | non |  |  | canal  |
| audience | CharField | non |  |  | audience  |
| due_on | DateField | oui |  |  | échéance  |
| owner | ForeignKey | non |  | auth.User | owner  |
| cost | DecimalField | non | 0 |  | cost  |
| indicator | CharField | non |  |  | indicator  |
| target_value | CharField | non |  |  | target  |
| actual_value | CharField | non |  |  | result  |
| state | CharField | non | todo |  | progress  |
