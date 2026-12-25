# Dictionnaire de données — Bibliothèque

Généré depuis `models.py`.


## Record — record

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| format | CharField | non | marc21 |  | MARC format  |
| marc | JSONField | non |  |  | marc  |
| title | CharField | oui |  |  | titre  |
| author | CharField | non |  |  | main author  |
| isbn | CharField | non |  |  | isbn  |
| publisher | CharField | non |  |  | publisher  |
| year | CharField | non |  |  | year  |
| subjects | CharField | non |  |  | subjects  |
| language | CharField | non |  |  | language  |
| doc_type | CharField | non | book |  | document type  |
| source_id | CharField | non |  |  | identifier in the source system (001)  |
| published | BooleanField | non | True |  | visible in the OPAC  |

## ItemType — item type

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
| loanable | BooleanField | non | True |  | loanable  |
| loan_days | PositiveSmallIntegerField | non | 21 |  | loan period (days)  |

Contrainte `uniq_lib_itemtype_code`.

## Item — item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| record | ForeignKey | oui |  | omni_library.Record | record  |
| barcode | CharField | oui |  |  | code-barres  |
| call_number | CharField | non |  |  | shelf mark (cote)  |
| item_type | ForeignKey | oui |  | omni_library.ItemType | item type  |
| location | CharField | non |  |  | location / branch  |
| price | DecimalField | non | 0 |  | price  |
| acquired_on | DateField | non |  |  | acquired on  |
| status | CharField | non | available |  | status  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `lib_item_barcode`.

## PatronCategory — patron category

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
| max_loans | PositiveSmallIntegerField | non | 5 |  | maximum loans  |
| max_renewals | PositiveSmallIntegerField | non | 1 |  | renewals  |
| fine_per_day | DecimalField | non | 0 |  | fine per day late  |
| max_fines | DecimalField | non | 0 |  | borrowing blocked above fines of  |
| annual_fee | DecimalField | non | 0 |  | annual fee  |

Contrainte `uniq_lib_patroncat_code`.

## Patron — patron

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | contact  |
| card_number | CharField | oui |  |  | card number  |
| category | ForeignKey | oui |  | omni_library.PatronCategory | category  |
| expires_on | DateField | oui |  |  | membership expires  |
| blocked | BooleanField | non | False |  | blocked  |

Contrainte `lib_card`.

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
| item | ForeignKey | oui |  | omni_library.Item | item  |
| patron | ForeignKey | oui |  | omni_library.Patron | patron  |
| issued_on | DateField | oui |  |  | issued on  |
| due_on | DateField | oui |  |  | due on  |
| returned_on | DateField | non |  |  | returned on  |
| renewals | PositiveSmallIntegerField | non | 0 |  | renewals  |
| fine | DecimalField | non | 0 |  | fine  |

## Hold — hold

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| record | ForeignKey | oui |  | omni_library.Record | record  |
| patron | ForeignKey | oui |  | omni_library.Patron | patron  |
| item | ForeignKey | non |  | omni_library.Item | item  |
| ready_until | DateField | non |  |  | ready until  |
| status | CharField | non | waiting |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Fine — fine

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| patron | ForeignKey | oui |  | omni_library.Patron | patron  |
| loan | ForeignKey | non |  | omni_library.Loan | loan  |
| reason | CharField | oui |  |  | reason  |
| amount | DecimalField | non | 0 |  | amount  |
| paid | DecimalField | non | 0 |  | paid  |
