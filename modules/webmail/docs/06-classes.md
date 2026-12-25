# Dictionnaire de données — Webmail

Généré depuis `models.py`.


## EmailTag — e-mail tag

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
| color | CharField | non | #64748b |  | colour  |

Contrainte `uniq_wm_tag_code`.

## EmailAccount — e-mail account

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
| address | CharField | oui |  |  | e-mail address  |
| display_name | CharField | non |  |  | sender name  |
| owner | ForeignKey | non |  | auth.User | owner  |
| shared | BooleanField | non | False |  | shared mailbox — A service mailbox: its delegates read it (RG03) |
| imap_host | CharField | oui |  |  | IMAP server  |
| imap_port | PositiveIntegerField | non | 993 |  | IMAP port  |
| imap_security | CharField | non | ssl |  | IMAP security  |
| smtp_host | CharField | oui |  |  | SMTP server  |
| smtp_port | PositiveIntegerField | non | 465 |  | SMTP port  |
| smtp_security | CharField | non | ssl |  | SMTP security  |
| username | CharField | oui |  |  | login  |
| secret | TextField | non |  |  | encrypted password  |
| signature | TextField | non |  |  | signature  |
| folders_synced | CharField | non | INBOX |  | folders synchronised — Remote names separated by commas |
| leave_on_server | BooleanField | non | True |  | leave messages on the server  |
| last_synced_at | DateTimeField | non |  |  | last synchronisation  |
| last_sync_error | TextField | non |  |  | last error  |
| status | CharField | non | active |  | statut  |
| status_reason | CharField | non |  |  | reason  |

## Delegate — delegate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_webmail.EmailAccount | e-mail account  |
| user | ForeignKey | oui |  | auth.User | person  |
| can_send | BooleanField | non | False |  | may send  |

Contrainte `wm_delegate_unique`.

## MailFolder — mail folder

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_webmail.EmailAccount | e-mail account  |
| name | CharField | oui |  |  | nom  |
| kind | CharField | non | custom |  | type  |
| remote_name | CharField | non |  |  | name on the server  |
| uid_validity | BigIntegerField | non |  |  | UIDVALIDITY  |
| last_uid | BigIntegerField | non | 0 |  | last UID read  |
| unread | PositiveIntegerField | non | 0 |  | unread  |

Contrainte `wm_folder_unique`.

## Thread — conversation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_webmail.EmailAccount | e-mail account  |
| subject | CharField | non |  |  | objet  |
| root_message_id | CharField | non |  |  | first Message-ID  |
| message_count | PositiveIntegerField | non | 0 |  | messages  |
| last_at | DateTimeField | non |  |  | last message  |

## EmailMessage — e-mail

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_webmail.EmailAccount | e-mail account  |
| folder | ForeignKey | non |  | omni_webmail.MailFolder | folder  |
| thread | ForeignKey | non |  | omni_webmail.Thread | conversation  |
| incoming | BooleanField | non | False |  | received  |
| uid | BigIntegerField | non |  |  | UID  |
| message_id | CharField | non |  |  | Message-ID  |
| in_reply_to | CharField | non |  |  | in reply to  |
| references | TextField | non |  |  | references  |
| subject | CharField | non |  |  | objet  |
| from_address | CharField | non |  |  | from  |
| from_name | CharField | non |  |  | sender name  |
| to | TextField | non |  |  | to — Addresses separated by commas |
| cc | TextField | non |  |  | cc  |
| bcc | TextField | non |  |  | bcc  |
| body_text | TextField | non |  |  | text  |
| body_html | TextField | non |  |  | HTML  |
| sent_at | DateTimeField | non |  |  | date  |
| size | PositiveIntegerField | non | 0 |  | size (bytes)  |
| is_read | BooleanField | non | False |  | read  |
| is_flagged | BooleanField | non | False |  | flagged  |
| is_answered | BooleanField | non | False |  | answered  |
| has_attachments | BooleanField | non | False |  | attachments  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | reason  |
| attempts | PositiveSmallIntegerField | non | 0 |  | send attempts  |
| next_attempt_at | DateTimeField | non |  |  | next attempt  |

## Attachment — attachment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| message | ForeignKey | oui |  | omni_webmail.EmailMessage | e-mail  |
| file | FileField | oui |  |  | fichier  |
| filename | CharField | non |  |  | nom  |
| content_type | CharField | non |  |  | type  |
| size | PositiveIntegerField | non | 0 |  | size (bytes)  |
| sha256 | CharField | non |  |  | SHA-256  |

## MessageTag — tag on an e-mail

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| message | ForeignKey | oui |  | omni_webmail.EmailMessage | e-mail  |
| tag | ForeignKey | oui |  | omni_webmail.EmailTag | tag  |

Contrainte `wm_message_tag_unique`.

## SortRule — sorting rule

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_webmail.EmailAccount | e-mail account  |
| name | CharField | oui |  |  | nom  |
| field | CharField | non | from |  | field  |
| contains | CharField | oui |  |  | contains  |
| move_to | ForeignKey | non |  | omni_webmail.MailFolder | move to  |
| add_tag | ForeignKey | non |  | omni_webmail.EmailTag | add the tag  |
| mark_read | BooleanField | non | False |  | mark as read  |
| stop | BooleanField | non | True |  | stop at this rule  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| hits | PositiveIntegerField | non | 0 |  | times applied  |

## Duplicate — duplicate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_webmail.EmailAccount | e-mail account  |
| existing | ForeignKey | non |  | omni_webmail.EmailMessage | message already there  |
| folder | ForeignKey | non |  | omni_webmail.MailFolder | folder  |
| incoming_uid | BigIntegerField | non |  |  | UID received  |
| incoming_message_id | CharField | non |  |  | Message-ID received  |
| subject | CharField | non |  |  | objet  |
| from_address | CharField | non |  |  | from  |
| received_at | DateTimeField | non |  |  | received at  |
| reason | CharField | non | message_id |  | reason  |
| raw | BinaryField | non |  |  | raw message  |
| status | CharField | non | pending |  | statut  |
| status_reason | CharField | non |  |  | decision note  |
| resolved_by | ForeignKey | non |  | auth.User | decided by  |
| resolved_at | DateTimeField | non |  |  | decided at  |

## SyncRun — synchronisation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_webmail.EmailAccount | e-mail account  |
| started_at | DateTimeField | non |  |  | start  |
| imported | PositiveIntegerField | non | 0 |  | imported  |
| duplicates | PositiveIntegerField | non | 0 |  | duplicates  |
| sent | PositiveIntegerField | non | 0 |  | sent  |
| ok | BooleanField | non | True |  | succeeded  |
| error | TextField | non |  |  | error  |
