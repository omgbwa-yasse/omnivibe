# Dictionnaire de données — Cabinet juridique / comptable

Généré depuis `models.py`.


## PracticeArea — practice area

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
| default_deadline_days | PositiveSmallIntegerField | non | 7 |  | default deadline reminder (days)  |

Contrainte `uniq_pf_area_code`.

## ActivityCode — activity code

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
| billable | BooleanField | non | True |  | billable by default  |

Contrainte `uniq_pf_activity_code`.

## ExpenseType — expense type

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
| taxable | BooleanField | non | False |  | subject to VAT  |

Contrainte `uniq_pf_expense_code`.

## Court — court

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
| city | CharField | non |  |  | ville  |

Contrainte `uniq_pf_court_code`.

## ClientCheck — client check

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| client | ForeignKey | oui |  | omni_contacts.Contact | client  |
| checked_on | DateField | oui |  |  | checked on  |
| id_document | CharField | oui |  |  | identity document or company register no.  |
| beneficial_owners | TextField | non |  |  | beneficial owners  |
| funds_origin | CharField | non |  |  | origin of funds  |
| pep | BooleanField | non | False |  | politically exposed person  |
| risk | CharField | non | standard |  | risk  |
| valid_until | DateField | non |  |  | valable jusqu'au  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |
| status | CharField | non | pending |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Rate — rate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| user | ForeignKey | non |  | auth.User | user  |
| grade | CharField | non |  |  | grade — Partner, senior, associate, trainee… when no person is given |
| area | ForeignKey | non |  | omni_professional_firm.PracticeArea | area  |
| hourly | DecimalField | non | 0 |  | hourly rate  |
| valid_from | DateField | oui |  |  | valable du  |

## Matter — matter

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | matter number  |
| client | ForeignKey | oui |  | omni_contacts.Contact | client  |
| title | CharField | oui |  |  | titre  |
| area | ForeignKey | oui |  | omni_professional_firm.PracticeArea | area  |
| responsible | ForeignKey | oui |  | auth.User | tiers  |
| fee_mode | CharField | non | hourly |  | fee arrangement  |
| fixed_fee | DecimalField | non | 0 |  | fixed fee / monthly retainer  |
| success_rate | DecimalField | non | 0 |  | success fee %  |
| budget | DecimalField | non | 0 |  | estimated budget  |
| court | CharField | non |  |  | court / authority  |
| court_ref | ForeignKey | non |  | omni_professional_firm.Court | court  |
| case_reference | CharField | non |  |  | docket / case number  |
| engagement_signed_on | DateField | non |  |  | engagement letter signed on  |
| project_ref | CharField | non |  |  | project (module 13)  |
| conflict_checked_by | ForeignKey | non |  | auth.User | conflict checked by  |
| conflict_hits | JSONField | non |  |  | conflict hits  |
| opened_on | DateField | non |  |  | opened on  |
| closed_on | DateField | non |  |  | closed on  |
| status | CharField | non | intake |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## MatterParty — matter party

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | contact  |
| role | CharField | oui |  |  | role  |

Contrainte `pf_party_unique`.

## MatterTeam — matter team

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| user | ForeignKey | oui |  | auth.User | user  |
| role | CharField | non | associate |  | role  |

Contrainte `pf_team_unique`.

## ConflictCheck — conflict check

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| hits | JSONField | non |  |  | hits  |
| waived_by | ForeignKey | non |  | auth.User | waived by  |
| waiver_reason | TextField | non |  |  | waiver reason  |

## EngagementLetter — engagement letter

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| version | PositiveSmallIntegerField | non | 1 |  | version  |
| scope | TextField | oui |  |  | scope of the engagement  |
| fee_terms | TextField | non |  |  | fee terms  |
| fee_mode | CharField | non | hourly |  | fee arrangement  |
| signed_on | DateField | non |  |  | signed on  |
| document | CharField | non |  |  | signed document reference  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Phase — phase

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| name | CharField | oui |  |  | nom  |
| order | PositiveSmallIntegerField | non | 0 |  | order  |
| budget | DecimalField | non | 0 |  | budget  |
| done | BooleanField | non | False |  | réalisé  |

## MatterDocument — matter document

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| title | CharField | oui |  |  | titre  |
| kind | CharField | non | other |  | type  |
| date | DateField | oui |  |  | date  |
| reference | CharField | non |  |  | reference or location  |
| confidential | BooleanField | non | False |  | restricted to the team  |

## TimeEntry — time entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| user | ForeignKey | oui |  | auth.User | user  |
| date | DateField | oui |  |  | date  |
| minutes | PositiveIntegerField | oui |  |  | minutes  |
| billed_minutes | PositiveIntegerField | non | 0 |  | billable minutes  |
| description | CharField | oui |  |  | work done  |
| billable | BooleanField | non | True |  | billable  |
| activity | ForeignKey | non |  | omni_professional_firm.ActivityCode | activity  |
| phase | ForeignKey | non |  | omni_professional_firm.Phase | phase  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |
| billed_amount | DecimalField | non | 0 |  | amount billed  |
| rate | DecimalField | non | 0 |  | hourly rate applied  |
| amount | DecimalField | non | 0 |  | value  |
| bill | ForeignKey | non |  | omni_professional_firm.Bill | bill  |
| status | CharField | non | draft |  | status  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `pf_time_positive`.

## Disbursement — disbursement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| date | DateField | oui |  |  | date  |
| label | CharField | oui |  |  | libellé  |
| amount | DecimalField | non | 0 |  | montant  |
| taxable | BooleanField | non | False |  | subject to VAT (expense, not a true disbursement)  |
| type | ForeignKey | non |  | omni_professional_firm.ExpenseType | type  |
| receipt | CharField | non |  |  | receipt reference  |
| bill | ForeignKey | non |  | omni_professional_firm.Bill | bill  |

## TrustTransaction — trust transaction

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| date | DateField | oui |  |  | date  |
| kind | CharField | oui |  |  | type  |
| amount | DecimalField | non | 0 |  | montant  |
| reference | CharField | non |  |  | référence  |
| balance_after | DecimalField | non | 0 |  | balance after  |

## Deadline — deadline

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| kind | CharField | non | procedural |  | type  |
| title | CharField | oui |  |  | titre  |
| due | DateField | oui |  |  | due  |
| owner | ForeignKey | oui |  | auth.User | owner  |
| done_on | DateField | non |  |  | done on  |
| remind_days | PositiveSmallIntegerField | non | 7 |  | remind (days before)  |
| recurrence | CharField | non |  |  | recurrence  |
| outcome | TextField | non |  |  | outcome (hearing result, filing reference)  |

## Bill — bill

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
| matter | ForeignKey | oui |  | omni_professional_firm.Matter | matter  |
| period_end | DateField | oui |  |  | work up to  |
| fees | DecimalField | non | 0 |  | fees  |
| disbursements_total | DecimalField | non | 0 |  | disbursements  |
| success_fee | DecimalField | non | 0 |  | success fee  |
| discount | DecimalField | non | 0 |  | discount  |
| trust_applied | DecimalField | non | 0 |  | paid from trust funds  |
| total | DecimalField | non | 0 |  | total invoiced  |
| paid | DecimalField | non | 0 |  | paid  |
| invoice_number | CharField | non |  |  | invoice number  |
| status | CharField | non | draft |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## BillLine — bill line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bill | ForeignKey | oui |  | omni_professional_firm.Bill | bill  |
| kind | CharField | oui |  |  | type  |
| time | ForeignKey | non |  | omni_professional_firm.TimeEntry | time  |
| disbursement | ForeignKey | non |  | omni_professional_firm.Disbursement | disbursement  |
| description | CharField | oui |  |  | description  |
| value | DecimalField | non | 0 |  | value  |
| amount | DecimalField | non | 0 |  | amount billed  |
| adjustment_reason | CharField | non |  |  | reason of the adjustment  |

## BillPayment — bill payment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bill | ForeignKey | oui |  | omni_professional_firm.Bill | bill  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| method | CharField | non | transfer |  | method  |
| reference | CharField | non |  |  | référence  |
