# Dictionnaire de données — Courtage en assurance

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
| is_life | BooleanField | non | False |  | life insurance  |
| tax_rate | DecimalField | non | 0 |  | insurance tax %  |
| compulsory | BooleanField | non | False |  | compulsory insurance  |

Contrainte `uniq_ib_branch_code`.

## CoverageType — coverage type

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
| branch | ForeignKey | oui |  | omni_insurance_brokerage.Branch | branch  |
| compulsory | BooleanField | non | False |  | compulsory for the branch  |

Contrainte `uniq_ib_coverage_code`.

## ClaimDocumentType — claim document type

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
| branch | ForeignKey | non |  | omni_insurance_brokerage.Branch | branch — Empty: every branch |
| required | BooleanField | non | True |  | required before settlement  |

Contrainte `uniq_ib_claimdoc_code`.

## Insurer — insurer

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
| code | CharField | oui |  |  | code  |
| approval_number | CharField | non |  |  | CIMA approval no.  |
| remittance_days | PositiveSmallIntegerField | non | 30 |  | premiums remitted within (days)  |
| is_active | BooleanField | non | True |  | is active  |

Contrainte `ib_insurer_code`.

## CommissionRate — commission rate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| insurer | ForeignKey | oui |  | omni_insurance_brokerage.Insurer | insurer  |
| branch | ForeignKey | oui |  | omni_insurance_brokerage.Branch | branch  |
| rate | DecimalField | non | 0 |  | commission % of net premium  |
| renewal_rate | DecimalField | non |  |  | commission % on renewals  |

Contrainte `ib_rate_unique`.

## Introducer — introducer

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
| code | CharField | oui |  |  | code  |
| share | DecimalField | non | 0 |  | share of the broker's commission %  |
| is_active | BooleanField | non | True |  | is active  |

Contrainte `ib_introducer_code`.

## Mandate — mandate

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
| signed_on | DateField | oui |  |  | signed on  |
| expires_on | DateField | non |  |  | expires on  |
| exclusive | BooleanField | non | True |  | exclusive  |
| reference | CharField | non |  |  | reference of the signed letter  |
| status | CharField | non | active |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Quote — quote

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
| client | ForeignKey | oui |  | omni_contacts.Contact | client  |
| branch | ForeignKey | oui |  | omni_insurance_brokerage.Branch | branch  |
| risk | TextField | oui |  |  | risk description  |
| sum_insured | DecimalField | non | 0 |  | sum insured  |
| start | DateField | oui |  |  | requested start  |
| status | CharField | non | open |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Offer — offer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| quote | ForeignKey | oui |  | omni_insurance_brokerage.Quote | quote  |
| insurer | ForeignKey | oui |  | omni_insurance_brokerage.Insurer | insurer  |
| net_premium | DecimalField | non | 0 |  | net premium  |
| fees | DecimalField | non | 0 |  | policy fees (accessoires)  |
| deductible | DecimalField | non | 0 |  | deductible  |
| terms | TextField | non |  |  | cover and exclusions  |
| chosen | BooleanField | non | False |  | chosen  |

## Policy — policy

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | broker reference  |
| insurer_number | CharField | non |  |  | insurer policy number  |
| client | ForeignKey | oui |  | omni_contacts.Contact | client  |
| insurer | ForeignKey | oui |  | omni_insurance_brokerage.Insurer | insurer  |
| branch | ForeignKey | oui |  | omni_insurance_brokerage.Branch | branch  |
| quote | ForeignKey | non |  | omni_insurance_brokerage.Quote | quote  |
| previous | ForeignKey | non |  | omni_insurance_brokerage.Policy | previous  |
| risk | TextField | oui |  |  | insured risk  |
| sum_insured | DecimalField | non | 0 |  | sum insured  |
| start | DateField | oui |  |  | début  |
| end | DateField | oui |  |  | fin  |
| net_premium | DecimalField | non | 0 |  | net premium  |
| fees | DecimalField | non | 0 |  | policy fees  |
| tax | DecimalField | non | 0 |  | taxe  |
| total_premium | DecimalField | non | 0 |  | total premium  |
| commission | DecimalField | non | 0 |  | commission  |
| invoice_number | CharField | non |  |  | invoice number  |
| paid | DecimalField | non | 0 |  | premium collected  |
| tacit_renewal | BooleanField | non | True |  | tacit renewal  |
| introducer | ForeignKey | non |  | omni_insurance_brokerage.Introducer | introducer  |
| installments | PositiveSmallIntegerField | non | 1 |  | number of premium instalments  |
| refund | DecimalField | non | 0 |  | premium refunded at cancellation  |
| cancelled_on | DateField | non |  |  | cancelled on  |
| status | CharField | non | draft |  | status  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `ib_policy_dates`.

## PolicyCover — policy cover

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| coverage | ForeignKey | oui |  | omni_insurance_brokerage.CoverageType | coverage  |
| limit | DecimalField | non | 0 |  | limit  |
| deductible | DecimalField | non | 0 |  | deductible  |
| premium | DecimalField | non | 0 |  | net premium of the cover  |

Contrainte `ib_cover_unique`.

## InsuredItem — insured item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| kind | CharField | non | vehicle |  | type  |
| identifier | CharField | oui |  |  | identifier (plate, address, name)  |
| description | CharField | non |  |  | description  |
| value | DecimalField | non | 0 |  | insured value  |
| added_on | DateField | non |  |  | added on  |
| removed_on | DateField | non |  |  | removed on  |

## PremiumInstallment — premium installment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| n | PositiveSmallIntegerField | oui |  |  | no.  |
| due_on | DateField | oui |  |  | échéance  |
| amount | DecimalField | non | 0 |  | montant  |
| paid | DecimalField | non | 0 |  | paid  |

Contrainte `ib_installment_n`.

## PremiumPayment — premium payment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| method | CharField | non | cash |  | method  |
| reference | CharField | non |  |  | référence  |

## Certificate — certificate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| item | ForeignKey | non |  | omni_insurance_brokerage.InsuredItem | item  |
| number | CharField | oui |  |  | certificate no.  |
| issued_on | DateField | oui |  |  | issued on  |
| valid_until | DateField | oui |  |  | valable jusqu'au  |
| status | CharField | non | valid |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `ib_certificate_number`.

## Endorsement — endorsement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| date | DateField | oui |  |  | effective date  |
| description | CharField | oui |  |  | change  |
| premium_delta | DecimalField | non | 0 |  | net premium change (negative = refund)  |
| invoice_number | CharField | non |  |  | invoice number  |

## Remittance — remittance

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
| insurer | ForeignKey | oui |  | omni_insurance_brokerage.Insurer | insurer  |
| period_end | DateField | oui |  |  | premiums collected up to  |
| gross | DecimalField | non | 0 |  | premiums collected  |
| commission | DecimalField | non | 0 |  | commission kept  |
| net | DecimalField | non | 0 |  | net due to the insurer  |
| status | CharField | non | draft |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Claim — claim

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
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| occurred_on | DateField | oui |  |  | date of loss  |
| declared_on | DateField | oui |  |  | declared on  |
| description | TextField | oui |  |  | circumstances  |
| estimated | DecimalField | non | 0 |  | estimated loss  |
| settled_amount | DecimalField | non | 0 |  | amount paid by the insurer  |
| insurer_reference | CharField | non |  |  | insurer reference  |
| late_declaration | BooleanField | non | False |  | late declaration  |
| item | ForeignKey | non |  | omni_insurance_brokerage.InsuredItem | item  |
| third_party | CharField | non |  |  | third party involved  |
| expert | CharField | non |  |  | loss adjuster  |
| expert_report_on | DateField | non |  |  | adjuster's report on  |
| received | DecimalField | non | 0 |  | received from the insurer  |
| paid_to_client | DecimalField | non | 0 |  | paid to the client  |
| status | CharField | non | declared |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## ClaimDocument — claim document

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| claim | ForeignKey | oui |  | omni_insurance_brokerage.Claim | claim  |
| type | ForeignKey | oui |  | omni_insurance_brokerage.ClaimDocumentType | type  |
| received_on | DateField | non |  |  | received on  |
| reference | CharField | non |  |  | référence  |

Contrainte `ib_claimdoc_unique`.

## ClaimPayment — claim payment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| claim | ForeignKey | oui |  | omni_insurance_brokerage.Claim | claim  |
| direction | CharField | oui |  |  | sens  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| reference | CharField | non |  |  | référence  |

## IntroducerCommission — introducer commission

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| introducer | ForeignKey | oui |  | omni_insurance_brokerage.Introducer | introducer  |
| policy | ForeignKey | oui |  | omni_insurance_brokerage.Policy | policy  |
| base | DecimalField | non | 0 |  | broker commission  |
| amount | DecimalField | non | 0 |  | montant  |
| paid_on | DateField | non |  |  | paid on  |
| status | CharField | non | due |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Complaint — complaint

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
| policy | ForeignKey | non |  | omni_insurance_brokerage.Policy | policy  |
| claim | ForeignKey | non |  | omni_insurance_brokerage.Claim | claim  |
| received_on | DateField | oui |  |  | received on  |
| subject | CharField | oui |  |  | objet  |
| details | TextField | non |  |  | details  |
| acknowledged_on | DateField | non |  |  | acknowledged on  |
| answered_on | DateField | non |  |  | answered on  |
| answer | TextField | non |  |  | answer  |
| status | CharField | non | received |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
