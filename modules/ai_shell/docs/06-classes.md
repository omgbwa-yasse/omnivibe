# Dictionnaire de données — AI console

Généré depuis `models.py`.


## ModulePolicy — module policy

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| module | CharField | oui |  |  | module  |
| access | CharField | non | write |  | AI access  |
| note | CharField | non |  |  | note  |

Contrainte `aish_policy_unique`.

## PendingCommand — pending command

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
| channel | CharField | non | console |  | channel  |
| command | TextField | oui |  |  | command  |
| preview | TextField | non |  |  | preview  |
| result | TextField | non |  |  | result  |
| expires_at | DateTimeField | oui |  |  | expires at  |
| status | CharField | non | pending |  | statut  |
| decided_at | DateTimeField | non |  |  | decided at  |

## AccessToken — access token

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
| name | CharField | oui |  |  | nom  |
| scope | CharField | non | read |  | scope  |
| modules | CharField | non |  |  | modules — Modules separated by commas; empty = every module allowed to the AI |
| prefix | CharField | oui |  |  | prefix  |
| token_hash | CharField | oui |  |  | token hash  |
| expires_at | DateTimeField | non |  |  | expires at  |
| last_used_at | DateTimeField | non |  |  | last used  |
| revoked_at | DateTimeField | non |  |  | revoked at  |

## CommandLog — command

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| user | ForeignKey | non |  | auth.User | person  |
| channel | CharField | oui |  |  | channel  |
| command | TextField | oui |  |  | command  |
| verb | CharField | oui |  |  | verb  |
| target | CharField | non |  |  | target  |
| status | CharField | oui |  |  | statut  |
| message | CharField | non |  |  | message  |
| output_chars | PositiveIntegerField | non | 0 |  | output size  |
| duration_ms | PositiveIntegerField | non | 0 |  | duration (ms)  |
| token | ForeignKey | non |  | omni_ai_shell.AccessToken | access token  |
