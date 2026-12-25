# Dictionnaire de données — Internal chat

Généré depuis `models.py`.


## Channel — channel

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| kind | CharField | non | public |  | type  |
| name | CharField | non |  |  | nom  |
| topic | CharField | non |  |  | topic  |
| description | TextField | non |  |  | description  |
| unit | ForeignKey | non |  | omni_core.Unit | unit  |
| direct_key | CharField | non |  |  | pair  |
| last_message_at | DateTimeField | non |  |  | last message  |
| message_count | PositiveIntegerField | non | 0 |  | messages  |
| status | CharField | non | active |  | statut  |
| status_reason | CharField | non |  |  | reason  |

Contrainte `chat_channel_name_unique`.

Contrainte `chat_direct_unique`.

## ChannelMember — channel member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| channel | ForeignKey | oui |  | omni_chat.Channel | channel  |
| user | ForeignKey | oui |  | auth.User | person  |
| role | CharField | non | member |  | role  |
| muted | BooleanField | non | False |  | muted  |
| last_read_at | DateTimeField | non |  |  | last read  |
| unread | PositiveIntegerField | non | 0 |  | unread  |
| mentions_unread | PositiveIntegerField | non | 0 |  | unread mentions  |
| from_unit | BooleanField | non | False |  | added by the organisation chart  |

Contrainte `chat_member_unique`.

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
| channel | ForeignKey | oui |  | omni_chat.Channel | channel  |
| parent | ForeignKey | non |  | omni_chat.Message | in reply to  |
| author | ForeignKey | non |  | auth.User | author  |
| body | TextField | non |  |  | text  |
| mentions | JSONField | non |  |  | people mentioned  |
| mention_all | BooleanField | non | False |  | @channel  |
| reply_count | PositiveIntegerField | non | 0 |  | replies  |
| is_pinned | BooleanField | non | False |  | pinned  |
| edited_at | DateTimeField | non |  |  | edited at  |
| deleted_at | DateTimeField | non |  |  | deleted at  |
| hidden_at | DateTimeField | non |  |  | hidden at  |
| hidden_by | ForeignKey | non |  | auth.User | hidden by  |
| hidden_reason | CharField | non |  |  | moderation reason  |

## Attachment — fichier

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| message | ForeignKey | oui |  | omni_chat.Message | message  |
| file | FileField | oui |  |  | fichier  |
| filename | CharField | non |  |  | nom  |
| content_type | CharField | non |  |  | type  |
| size | PositiveIntegerField | non | 0 |  | size (bytes)  |
| sha256 | CharField | non |  |  | SHA-256  |

## Reaction — reaction

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| message | ForeignKey | oui |  | omni_chat.Message | message  |
| user | ForeignKey | oui |  | auth.User | person  |
| emoji | CharField | oui |  |  | emoji  |

Contrainte `chat_reaction_unique`.

## SavedMessage — saved message

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| message | ForeignKey | oui |  | omni_chat.Message | message  |
| user | ForeignKey | oui |  | auth.User | person  |
| note | CharField | non |  |  | note  |

Contrainte `chat_saved_unique`.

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
| user | ForeignKey | oui |  | auth.User | person  |
| state | CharField | non | available |  | statut  |
| message | CharField | non |  |  | status message  |
| until | DateTimeField | non |  |  | until  |
| last_seen_at | DateTimeField | non |  |  | last seen  |

Contrainte `chat_presence_unique`.

## ModerationLog — moderation entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| message | ForeignKey | non |  | omni_chat.Message | message  |
| channel | ForeignKey | oui |  | omni_chat.Channel | channel  |
| action | CharField | oui |  |  | action  |
| reason | CharField | non |  |  | reason  |
| excerpt | CharField | non |  |  | excerpt  |
| at | DateTimeField | non |  |  | at  |
