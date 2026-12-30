# Dictionnaire de données — Office

Généré depuis `models.py`.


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
| owner | ForeignKey | non |  | auth.User | owner  |
| parent | ForeignKey | non |  | omni_office.Folder | parent folder  |
| name | CharField | oui |  |  | nom  |
| color | CharField | non |  |  | couleur  |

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
| owner | ForeignKey | non |  | auth.User | owner  |
| folder | ForeignKey | non |  | omni_office.Folder | folder  |
| name | CharField | oui |  |  | nom  |
| kind | CharField | non | file |  | type — file, note, word, sheet, slides |
| description | TextField | non |  |  | description  |
| tags | JSONField | non |  |  | étiquettes  |
| color | CharField | non |  |  | couleur  |
| content | JSONField | non |  |  | contenu  |
| text | TextField | non |  |  | text  |
| epoch | PositiveIntegerField | non | 1 |  | content generation  |
| seq | PositiveBigIntegerField | non | 0 |  | last update  |
| saved_seq | PositiveBigIntegerField | non | 0 |  | last saved update  |
| seeded | BooleanField | non | False |  | open for live edition  |
| edited_at | DateTimeField | non |  |  | edited at  |
| edited_by | ForeignKey | non |  | auth.User | edited by  |
| filename | CharField | non |  |  | original file  |
| mime | CharField | non |  |  | file type  |
| size | PositiveBigIntegerField | non | 0 |  | size (bytes)  |
| sha256 | CharField | non |  |  | SHA-256  |
| where | CharField | non |  |  | storage space  |
| storage_ref | CharField | non |  |  | storage reference  |
| source | CharField | non |  |  | comes from — Fiche d'une autre application à laquelle ce document appartient |
| trashed_at | DateTimeField | non |  |  | in the trash since  |

## Asset — picture

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| document | ForeignKey | oui |  | omni_office.Document | document  |
| name | CharField | non |  |  | nom  |
| mime | CharField | oui |  |  | file type  |
| size | PositiveBigIntegerField | non | 0 |  | size (bytes)  |
| where | CharField | oui |  |  | storage space  |
| storage_ref | CharField | oui |  |  | storage reference  |

## PersonalMark — personal mark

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
| document | ForeignKey | oui |  | omni_office.Document | document  |
| starred | BooleanField | non | False |  | favourite  |
| opened_at | DateTimeField | non |  |  | opened at  |
| pinned | BooleanField | non | False |  | pinned  |
| put_away_at | DateTimeField | non |  |  | put away at  |
| remind_at | DateTimeField | non |  |  | reminder  |
| repeat | CharField | non |  |  | repeated  |

Contrainte `uniq_office_mark`.

## Share — share

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| document | ForeignKey | non |  | omni_office.Document | document  |
| folder | ForeignKey | non |  | omni_office.Folder | folder  |
| user | ForeignKey | non |  | auth.User | person  |
| unit | ForeignKey | non |  | omni_core.Unit | unité  |
| everyone | BooleanField | non | False |  | whole entity  |
| level | CharField | non | view |  | right  |
| until | DateField | non |  |  | until  |

Contrainte `office_share_one_target`.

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
| document | ForeignKey | oui |  | omni_office.Document | document  |
| level | CharField | non | view |  | right  |
| can_download | BooleanField | non | True |  | download allowed  |
| token_hash | CharField | oui |  |  | token hash  |
| expires_at | DateTimeField | oui |  |  | expires at  |
| revoked_at | DateTimeField | non |  |  | revoked at  |
| uses | PositiveIntegerField | non | 0 |  | uses  |

## Update — update

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| document | ForeignKey | oui |  | omni_office.Document | document  |
| epoch | PositiveIntegerField | oui |  |  | epoch  |
| seq | PositiveBigIntegerField | oui |  |  | seq  |
| client | CharField | non |  |  | client  |
| data | BinaryField | oui |  |  | data  |
| at | DateTimeField | non |  |  | at  |

Contrainte `uniq_office_update`.

## Version — version

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| document | ForeignKey | oui |  | omni_office.Document | document  |
| number | PositiveIntegerField | oui |  |  | numéro  |
| reason | CharField | non | auto |  | origin  |
| label | CharField | non |  |  | libellé  |
| content | JSONField | non |  |  | contenu  |
| text | TextField | non |  |  | text  |
| digest | CharField | non |  |  | fingerprint  |

Contrainte `uniq_office_version`.

## Comment — commentaire

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| document | ForeignKey | oui |  | omni_office.Document | document  |
| parent | ForeignKey | non |  | omni_office.Comment | en réponse à  |
| author | ForeignKey | non |  | auth.User | author  |
| body | TextField | non |  |  | text  |
| quote | CharField | non |  |  | passage  |
| anchor | JSONField | non |  |  | place  |
| is_suggestion | BooleanField | non | False |  | suggestion  |
| replacement | TextField | non |  |  | suggested text  |
| status | CharField | non | open |  | statut  |
| closed_by | ForeignKey | non |  | auth.User | closed by  |

## Template — modèle de document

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
| kind | CharField | oui |  |  | type  |
| description | CharField | non |  |  | description  |
| content | JSONField | non |  |  | contenu  |

Contrainte `uniq_office_template_code`.
