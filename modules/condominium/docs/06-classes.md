# Dictionnaire de données — Syndic de copropriété

Généré depuis `models.py`.


## Condominium — condominium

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
| address | CharField | non |  |  | adresse  |
| registration | CharField | non |  |  | registration number  |
| works_fund_rate | DecimalField | non | 0 |  | works fund % of the budget  |

Contrainte `uniq_condo_condominium_code`.

## Lot — lot

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| condominium | ForeignKey | oui |  | omni_condominium.Condominium | condominium  |
| number | CharField | oui |  |  | lot number  |
| kind | CharField | non | apartment |  | type  |
| floor | CharField | non |  |  | floor  |
| owner | ForeignKey | oui |  | omni_contacts.Contact | co-owner  |
| shares | PositiveIntegerField | oui |  |  | general shares (tantièmes)  |

Contrainte `condo_lot_number`.

Contrainte `condo_lot_shares_positive`.

## AllocationKey — allocation key

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| condominium | ForeignKey | oui |  | omni_condominium.Condominium | condominium  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| is_general | BooleanField | non | False |  | general key (lot shares)  |

Contrainte `condo_key_code`.

## KeyShare — key share

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| key | ForeignKey | oui |  | omni_condominium.AllocationKey | key  |
| lot | ForeignKey | oui |  | omni_condominium.Lot | lot  |
| shares | PositiveIntegerField | oui |  |  | shares  |

Contrainte `condo_keyshare_unique`.

## Budget — budget

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| condominium | ForeignKey | oui |  | omni_condominium.Condominium | condominium  |
| year | PositiveSmallIntegerField | oui |  |  | year  |
| total | DecimalField | non | 0 |  | total  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `condo_budget_year`.

## BudgetLine — budget line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| budget | ForeignKey | oui |  | omni_condominium.Budget | budget  |
| key | ForeignKey | oui |  | omni_condominium.AllocationKey | key  |
| label | CharField | oui |  |  | libellé  |
| amount | DecimalField | non | 0 |  | amount  |

## FundCall — fund call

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
| condominium | ForeignKey | oui |  | omni_condominium.Condominium | condominium  |
| kind | CharField | non | budget |  | type  |
| budget | ForeignKey | non |  | omni_condominium.Budget | budget  |
| fraction | DecimalField | non | 0.25 |  | fraction of the budget  |
| key | ForeignKey | non |  | omni_condominium.AllocationKey | key — Works / exceptional: key and amount |
| amount | DecimalField | non | 0 |  | amount (works / exceptional)  |
| label | CharField | oui |  |  | libellé  |
| due_date | DateField | oui |  |  | échéance  |
| total | DecimalField | non | 0 |  | total called  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## CallShare — call share

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| call | ForeignKey | oui |  | omni_condominium.FundCall | call  |
| lot | ForeignKey | oui |  | omni_condominium.Lot | lot  |
| owner | ForeignKey | oui |  | omni_contacts.Contact | owner  |
| amount | DecimalField | non | 0 |  | amount  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |

Contrainte `condo_callshare_unique`.

## Expense — expense

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| condominium | ForeignKey | oui |  | omni_condominium.Condominium | condominium  |
| budget | ForeignKey | oui |  | omni_condominium.Budget | budget  |
| key | ForeignKey | oui |  | omni_condominium.AllocationKey | key  |
| supplier | ForeignKey | non |  | omni_contacts.Contact | supplier  |
| date | DateField | oui |  |  | date  |
| label | CharField | oui |  |  | libellé  |
| amount | DecimalField | non | 0 |  | amount  |
| account | CharField | non | 605 |  | expense account  |
| entry_ref | CharField | non |  |  | accounting entry  |

## Assembly — assembly

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| condominium | ForeignKey | oui |  | omni_condominium.Condominium | condominium  |
| kind | CharField | non | ordinary |  | type  |
| date | DateTimeField | oui |  |  | date  |
| place | CharField | non |  |  | place  |
| convened_on | DateField | non |  |  | convened on  |
| present_shares | PositiveIntegerField | non | 0 |  | shares present or represented  |
| minutes | TextField | non |  |  | minutes  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Resolution — resolution

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| assembly | ForeignKey | oui |  | omni_condominium.Assembly | assembly  |
| order | PositiveSmallIntegerField | non | 1 |  | item  |
| title | CharField | oui |  |  | titre  |
| text | TextField | non |  |  | text  |
| majority | CharField | non | simple |  | majority  |
| shares_for | PositiveIntegerField | non | 0 |  | shares for  |
| shares_against | PositiveIntegerField | non | 0 |  | shares against  |
| shares_abstain | PositiveIntegerField | non | 0 |  | shares abstain  |
| result | CharField | non | pending |  | result  |

## Vote — vote

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| resolution | ForeignKey | oui |  | omni_condominium.Resolution | resolution  |
| lot | ForeignKey | oui |  | omni_condominium.Lot | lot  |
| choice | CharField | oui |  |  | choice  |
| proxy | ForeignKey | non |  | omni_contacts.Contact | voted by proxy  |

Contrainte `condo_one_vote_per_lot`.

## Works — works

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| condominium | ForeignKey | oui |  | omni_condominium.Condominium | condominium  |
| title | CharField | oui |  |  | titre  |
| resolution | ForeignKey | non |  | omni_condominium.Resolution | resolution  |
| contractor | ForeignKey | non |  | omni_contacts.Contact | contractor  |
| budget_amount | DecimalField | non | 0 |  | budget  |
| status | CharField | non | proposed |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
