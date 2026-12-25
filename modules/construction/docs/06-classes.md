# Dictionnaire de données — BTP / construction

Généré depuis `models.py`.


## WorkUnit — work unit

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

Contrainte `uniq_btp_workunit_code`.

## Site — site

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
| client | ForeignKey | oui |  | omni_contacts.Contact | client (project owner)  |
| project | ForeignKey | non |  | omni_projects.Project | project (module 13)  |
| address | CharField | non |  |  | adresse  |
| planned_start | DateField | non |  |  | planned start  |
| planned_end | DateField | non |  |  | planned end  |
| contract_amount | DecimalField | non | 0 |  | contract amount (excl. tax)  |
| currency | CharField | non | XAF |  | devise  |
| tax_rate | DecimalField | non | 19.25 |  | tax rate %  |
| retention_rate | DecimalField | non | 5 |  | retention %  |
| advance_amount | DecimalField | non | 0 |  | start-up advance  |
| received_on | DateField | non |  |  | provisional acceptance  |
| guarantee_end | DateField | non |  |  | end of guarantee period  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | reason  |

Contrainte `uniq_btp_site_code`.

## Estimate — estimate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| site | ForeignKey | oui |  | omni_construction.Site | site  |
| title | CharField | oui |  |  | titre  |
| total | DecimalField | non | 0 |  | total excl. tax  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | reason  |

## EstimateLine — estimate line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| estimate | ForeignKey | oui |  | omni_construction.Estimate | estimate  |
| lot | CharField | non |  |  | lot — e.g. Gros œuvre, Plomberie |
| code | CharField | oui |  |  | item  |
| description | CharField | oui |  |  | description  |
| unit | ForeignKey | oui |  | omni_construction.WorkUnit | unit  |
| quantity | DecimalField | non | 0 |  | quantity  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| amount | DecimalField | non | 0 |  | amount  |

Contrainte `btp_estimate_item_unique`.

## ProgressStatement — progress statement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| site | ForeignKey | oui |  | omni_construction.Site | site  |
| period_end | DateField | oui |  |  | period end  |
| cumulative | DecimalField | non | 0 |  | cumulative works  |
| previous | DecimalField | non | 0 |  | previous cumulative  |
| period_amount | DecimalField | non | 0 |  | works of the period  |
| retention | DecimalField | non | 0 |  | retention  |
| advance_recovery | DecimalField | non | 0 |  | advance recovery  |
| net_untaxed | DecimalField | non | 0 |  | net excl. tax  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | reason  |

Contrainte `btp_one_statement_per_period`.

## StatementLine — statement line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| statement | ForeignKey | oui |  | omni_construction.ProgressStatement | statement  |
| item | ForeignKey | oui |  | omni_construction.EstimateLine | item  |
| cumulative_quantity | DecimalField | non | 0 |  | cumulative quantity done  |
| cumulative_amount | DecimalField | non | 0 |  | cumulative amount  |

Contrainte `btp_statement_item_unique`.

## Subcontract — subcontract

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_construction.Site | site  |
| subcontractor | ForeignKey | oui |  | omni_contacts.Contact | subcontractor  |
| scope | CharField | oui |  |  | scope of work  |
| amount | DecimalField | non | 0 |  | amount  |
| retention_rate | DecimalField | non | 5 |  | retention %  |
| approved_by_client | BooleanField | non | False |  | approved by the client  |
| paid | DecimalField | non | 0 |  | paid  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | reason  |

Contrainte `btp_sub_paid_le`.

## SiteDiary — site diary

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_construction.Site | site  |
| date | DateField | oui |  |  | date  |
| weather | CharField | non |  |  | weather  |
| workforce | PositiveIntegerField | non | 0 |  | workers on site  |
| works_done | TextField | non |  |  | works done  |
| incidents | TextField | non |  |  | incidents / safety  |
| visitors | TextField | non |  |  | visits  |

Contrainte `btp_one_diary_per_day`.

## MaterialIssue — material issue

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_construction.Site | site  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| quantity | DecimalField | oui |  |  | quantity  |
| date | DateField | oui |  |  | date  |
| stock_move_id | PositiveBigIntegerField | non |  |  | stock move id  |
