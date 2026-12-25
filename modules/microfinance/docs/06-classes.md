# Dictionnaire de données — Microfinance

Généré depuis `models.py`.


## Branch — branch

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
| address | CharField | non |  |  | adresse  |
| manager | ForeignKey | non |  | auth.User | branch manager  |
| opened_on | DateField | non |  |  | opened on  |

Contrainte `uniq_mf_branch_code`.

## EconomicSector — economic sector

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

Contrainte `uniq_mf_sector_code`.

## LoanPurpose — loan purpose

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
| sector | ForeignKey | non |  | omni_microfinance.EconomicSector | economic sector  |

Contrainte `uniq_mf_purpose_code`.

## GuaranteeType — guarantee type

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
| behaviour | CharField | non | collateral |  | behaviour  |
| haircut | DecimalField | non | 0 |  | haircut %  |
| requires_document | BooleanField | non | False |  | document deposited  |

Contrainte `uniq_mf_guaranteetype_code`.

## AccountingRule — accounting rule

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
| operation | CharField | oui |  |  | operation  |
| journal_code | CharField | non | MF |  | journal  |
| debit_account | CharField | non |  |  | debit account  |
| credit_account | CharField | non |  |  | credit account  |

Contrainte `uniq_mf_accountingrule_code`.

Contrainte `mf_accountingrule_operation`.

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
| number | CharField | non |  |  | member number  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | contact  |
| kind | CharField | non | individual |  | type  |
| branch | ForeignKey | non |  | omni_microfinance.Branch | branch  |
| officer | ForeignKey | non |  | auth.User | loan officer  |
| joined_on | DateField | oui |  |  | joined on  |
| gender | CharField | non |  |  | gender  |
| birth_date | DateField | non |  |  | birth date  |
| sector | ForeignKey | non |  | omni_microfinance.EconomicSector | economic sector  |
| occupation | CharField | non |  |  | activity  |
| monthly_income | DecimalField | non | 0 |  | declared monthly income  |
| is_insider | BooleanField | non | False |  | director, officer or staff  |
| share_capital | DecimalField | non | 0 |  | share capital paid  |
| status | CharField | non | candidate |  | statut  |
| exit_kind | CharField | non |  |  | exit  |
| left_on | DateField | non |  |  | left on  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mf_member_contact`.

## GroupMembership — group membership

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| group | ForeignKey | oui |  | omni_microfinance.Member | solidarity group  |
| member | ForeignKey | oui |  | omni_microfinance.Member | member  |
| role | CharField | non | member |  | role  |
| joined_on | DateField | oui |  |  | joined on  |
| left_on | DateField | non |  |  | left on  |

Contrainte `mf_group_member_active`.

## Beneficiary — beneficiary

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_microfinance.Member | member  |
| name | CharField | oui |  |  | nom  |
| relationship | CharField | oui |  |  | relationship  |
| phone | CharField | non |  |  | téléphone  |
| share | DecimalField | non | 100 |  | share %  |

## ShareTransaction — share transaction

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_microfinance.Member | member  |
| date | DateField | oui |  |  | date  |
| kind | CharField | oui |  |  | type  |
| count | PositiveIntegerField | oui |  |  | number of shares  |
| amount | DecimalField | non | 0 |  | montant  |
| reference | CharField | non |  |  | référence  |

## CashDesk — cash desk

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
| branch | ForeignKey | oui |  | omni_microfinance.Branch | branch  |
| max_cash | DecimalField | non | 0 |  | cash limit  |
| is_vault | BooleanField | non | False |  | vault  |

Contrainte `uniq_mf_cashdesk_code`.

## CashSession — cash session

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| desk | ForeignKey | oui |  | omni_microfinance.CashDesk | desk  |
| teller | ForeignKey | oui |  | auth.User | teller  |
| date | DateField | oui |  |  | date  |
| opening_cash | DecimalField | non | 0 |  | opening cash  |
| cash_in | DecimalField | non | 0 |  | cash in  |
| cash_out | DecimalField | non | 0 |  | cash out  |
| counted_cash | DecimalField | non |  |  | counted cash  |
| difference | DecimalField | non | 0 |  | écart  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| validated_by | ForeignKey | non |  | auth.User | validated by  |

Contrainte `mf_one_open_session_per_desk`.

## CashTransfer — cash transfer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| from_session | ForeignKey | oui |  | omni_microfinance.CashSession | from session  |
| to_desk | ForeignKey | oui |  | omni_microfinance.CashDesk | to desk  |
| to_session | ForeignKey | non |  | omni_microfinance.CashSession | to session  |
| amount | DecimalField | non | 0 |  | montant  |
| status | CharField | non | sent |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## SavingsProduct — savings product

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
| kind | CharField | non | demand |  | type  |
| annual_rate | DecimalField | non | 0 |  | annual interest %  |
| min_balance | DecimalField | non | 0 |  | minimum balance  |
| term_months | PositiveSmallIntegerField | non | 0 |  | term (months)  |
| monthly_fee | DecimalField | non | 0 |  | monthly fee  |
| withdrawal_fee | DecimalField | non | 0 |  | withdrawal fee  |
| early_withdrawal_penalty | DecimalField | non | 0 |  | early withdrawal penalty % of interest  |
| auto_renew | BooleanField | non | False |  | renewed at maturity  |

Contrainte `uniq_mf_savingsproduct_code`.

## SavingsAccount — savings account

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | numéro de compte  |
| member | ForeignKey | oui |  | omni_microfinance.Member | member  |
| co_holder | ForeignKey | non |  | omni_microfinance.Member | joint holder  |
| product | ForeignKey | oui |  | omni_microfinance.SavingsProduct | product  |
| opened_on | DateField | oui |  |  | opened on  |
| maturity | DateField | non |  |  | maturity  |
| balance | DecimalField | non | 0 |  | balance  |
| pledged | DecimalField | non | 0 |  | pledged as loan guarantee  |
| last_activity | DateField | non |  |  | last customer operation  |
| status | CharField | non | active |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mf_savings_non_negative`.

## SavingsTransaction — savings transaction

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_microfinance.SavingsAccount | account  |
| date | DateField | oui |  |  | date  |
| kind | CharField | oui |  |  | type  |
| amount | DecimalField | oui |  |  | amount (signed)  |
| balance_after | DecimalField | non | 0 |  | balance after  |
| reference | CharField | non |  |  | référence  |
| session | ForeignKey | non |  | omni_microfinance.CashSession | cash session  |
| reversal_of | OneToOneField | non |  | omni_microfinance.SavingsTransaction | reversal of  |

## StandingOrder — standing order

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_microfinance.SavingsAccount | account  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| status | CharField | non | active |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| last_run | DateField | non |  |  | last run  |

## LoanProduct — loan product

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
| method | CharField | non | declining |  | interest method  |
| frequency | CharField | non | monthly |  | frequency  |
| target | CharField | non | any |  | borrowers  |
| annual_rate | DecimalField | non | 0 |  | annual interest %  |
| fee_rate | DecimalField | non | 0 |  | application fee %  |
| insurance_rate | DecimalField | non | 0 |  | credit insurance %  |
| min_amount | DecimalField | non | 0 |  | minimum amount  |
| max_amount | DecimalField | non | 0 |  | maximum amount  |
| max_term_months | PositiveSmallIntegerField | non | 12 |  | maximum term (months)  |
| max_grace_periods | PositiveSmallIntegerField | non | 0 |  | maximum grace periods  |
| guarantee_ratio | DecimalField | non | 0 |  | guarantees required (% of the loan)  |
| savings_ratio | DecimalField | non | 0 |  | compulsory savings (% of the loan)  |
| late_daily_rate | DecimalField | non | 0 |  | late penalty per day %  |

Contrainte `uniq_mf_loanproduct_code`.

## CommitteeSession — committee session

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
| branch | ForeignKey | non |  | omni_microfinance.Branch | branch  |
| date | DateField | oui |  |  | date  |
| attendees | TextField | non |  |  | members present  |
| minutes | TextField | non |  |  | minutes  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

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
| number | CharField | non |  |  | numéro  |
| member | ForeignKey | oui |  | omni_microfinance.Member | member  |
| product | ForeignKey | oui |  | omni_microfinance.LoanProduct | product  |
| branch | ForeignKey | non |  | omni_microfinance.Branch | branch  |
| officer | ForeignKey | non |  | auth.User | loan officer  |
| purpose_type | ForeignKey | non |  | omni_microfinance.LoanPurpose | loan purpose  |
| amount | DecimalField | non | 0 |  | montant  |
| term_months | PositiveSmallIntegerField | oui |  |  | term (months)  |
| frequency | CharField | non |  |  | frequency  |
| grace_periods | PositiveSmallIntegerField | non | 0 |  | grace periods (interest only)  |
| annual_rate | DecimalField | non | 0 |  | annual interest %  |
| purpose | CharField | non |  |  | purpose  |
| first_due | DateField | non |  |  | first instalment  |
| fees | DecimalField | non | 0 |  | fees  |
| insurance | DecimalField | non | 0 |  | credit insurance  |
| effective_rate | DecimalField | non |  |  | effective annual rate (TEG) %  |
| disbursed_on | DateField | non |  |  | disbursed on  |
| disbursement_account | ForeignKey | non |  | omni_microfinance.SavingsAccount | disbursement account  |
| committee_decision | ForeignKey | non |  | omni_microfinance.CommitteeDecision | committee decision  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |
| restructured_count | PositiveSmallIntegerField | non | 0 |  | restructurings  |
| recovered | DecimalField | non | 0 |  | recovered after write-off  |
| pledges | JSONField | non |  |  | savings pledged  |
| officer_notes | TextField | non |  |  | credit committee notes  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mf_loan_positive`.

## CreditAnalysis — credit analysis

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | OneToOneField | oui |  | omni_microfinance.Loan | loan  |
| visit_on | DateField | non |  |  | field visit  |
| business_revenue | DecimalField | non | 0 |  | monthly business revenue  |
| business_expenses | DecimalField | non | 0 |  | monthly business expenses  |
| household_expenses | DecimalField | non | 0 |  | monthly household expenses  |
| other_debts | DecimalField | non | 0 |  | other monthly debt payments  |
| capacity | DecimalField | non | 0 |  | repayment capacity  |
| opinion | CharField | non | favourable |  | officer opinion  |
| notes | TextField | non |  |  | notes  |

## CommitteeDecision — committee decision

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| session | ForeignKey | oui |  | omni_microfinance.CommitteeSession | session  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| decision | CharField | oui |  |  | decision  |
| approved_amount | DecimalField | non |  |  | amount granted  |
| approved_term | PositiveSmallIntegerField | non |  |  | term granted (months)  |
| conditions | TextField | non |  |  | conditions  |

Contrainte `mf_decision_once_per_session`.

## Installment — installment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| n | PositiveSmallIntegerField | oui |  |  | no.  |
| due_date | DateField | oui |  |  | échéance  |
| principal | DecimalField | non | 0 |  | principal  |
| interest | DecimalField | non | 0 |  | interest  |
| paid_principal | DecimalField | non | 0 |  | principal paid  |
| paid_interest | DecimalField | non | 0 |  | interest paid  |
| paid_penalty | DecimalField | non | 0 |  | penalties paid  |
| paid_on | DateField | non |  |  | paid on  |

Contrainte `mf_installment_n`.

## Guarantee — guarantee

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| type | ForeignKey | non |  | omni_microfinance.GuaranteeType | guarantee type  |
| kind | CharField | non |  |  | type  |
| description | CharField | oui |  |  | description  |
| value | DecimalField | non | 0 |  | value declared  |
| retained_value | DecimalField | non | 0 |  | value retained  |
| document_ref | CharField | non |  |  | document reference  |
| guarantor | ForeignKey | non |  | omni_contacts.Contact | guarantor  |
| savings_account | ForeignKey | non |  | omni_microfinance.SavingsAccount | savings account  |
| status | CharField | non | held |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| realized_amount | DecimalField | non | 0 |  | amount realized  |

## Repayment — repayment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| date | DateField | oui |  |  | date  |
| kind | CharField | non | normal |  | type  |
| amount | DecimalField | non | 0 |  | montant  |
| penalty | DecimalField | non | 0 |  | penalties  |
| interest | DecimalField | non | 0 |  | interest  |
| principal | DecimalField | non | 0 |  | principal  |
| channel | CharField | non | cash |  | canal  |
| session | ForeignKey | non |  | omni_microfinance.CashSession | cash session  |
| allocation | JSONField | non |  |  | allocation  |
| reversal_of | OneToOneField | non |  | omni_microfinance.Repayment | reversal of  |

## Rescheduling — rescheduling

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| date | DateField | oui |  |  | date  |
| reason | TextField | oui |  |  | motif  |
| days_past_due | PositiveIntegerField | non | 0 |  | days past due  |
| outstanding_principal | DecimalField | non | 0 |  | principal outstanding  |
| capitalized_interest | DecimalField | non | 0 |  | interest capitalized  |
| new_term_months | PositiveSmallIntegerField | oui |  |  | new term (months)  |
| first_due | DateField | oui |  |  | first instalment  |

## RecoveryAction — recovery action

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| date | DateField | oui |  |  | date  |
| kind | CharField | oui |  |  | type  |
| result | TextField | non |  |  | result  |
| promise_on | DateField | non |  |  | payment promised on  |
| promise_amount | DecimalField | non | 0 |  | amount promised  |
| promise_kept | BooleanField | non |  |  | promise kept  |
| next_action_on | DateField | non |  |  | next action on  |

## ProvisionRun — provision run

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| date | DateField | oui |  |  | closing date  |
| outstanding | DecimalField | non | 0 |  | outstanding  |
| at_risk | DecimalField | non | 0 |  | portfolio at risk  |
| provisions | DecimalField | non | 0 |  | provisions required  |
| previous | DecimalField | non | 0 |  | provisions of the previous run  |
| change | DecimalField | non | 0 |  | charge (+) or reversal (−)  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mf_provisionrun_date`.

## ProvisionLine — provision line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| run | ForeignKey | oui |  | omni_microfinance.ProvisionRun | run  |
| loan | ForeignKey | oui |  | omni_microfinance.Loan | loan  |
| days_past_due | PositiveIntegerField | oui |  |  | days past due  |
| loan_class | CharField | oui |  |  | class  |
| restructured | BooleanField | non | False |  | restructured  |
| outstanding | DecimalField | non | 0 |  | outstanding  |
| rate | DecimalField | oui |  |  | provision rate %  |
| provision | DecimalField | non | 0 |  | provision  |
