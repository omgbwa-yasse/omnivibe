# Dictionnaire de données — Tontines

Généré depuis `models.py`.


## PenaltyType — penalty type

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
| amount | DecimalField | non | 0 |  | montant  |
| automatic | CharField | non |  |  | applied automatically on  |

Contrainte `uniq_tt_penaltytype_code`.

## AidType — aid type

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
| max_amount | DecimalField | non | 0 |  | maximum amount  |
| requires_document | BooleanField | non | True |  | supporting document required  |

Contrainte `uniq_tt_aidtype_code`.

## Tontine — tontine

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
| cycle | PositiveSmallIntegerField | non | 1 |  | cycle no.  |
| previous | ForeignKey | non |  | omni_tontines.Tontine | previous cycle  |
| share_amount | DecimalField | non | 0 |  | contribution per hand and session  |
| frequency | CharField | non | monthly |  | frequency  |
| allocation | CharField | non | order |  | beneficiary chosen by  |
| max_hands_per_member | PositiveSmallIntegerField | non | 3 |  | maximum hands per member  |
| entry_fee | DecimalField | non | 0 |  | entry fee (to the cash box)  |
| late_penalty | DecimalField | non | 0 |  | penalty for a late contribution  |
| absence_penalty | DecimalField | non | 0 |  | penalty for an absence  |
| solidarity_amount | DecimalField | non | 0 |  | solidarity fund contribution per hand and session  |
| host_fee | DecimalField | non | 0 |  | fee kept by the house per session  |
| guarantee_required | BooleanField | non | True |  | beneficiary must give a guarantor  |
| start_date | DateField | oui |  |  | first session  |
| venue | CharField | non |  |  | usual venue  |
| rules | TextField | non |  |  | internal rules  |
| status | CharField | non | draft |  | status  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `tt_code_cycle`.

## TontineMember — tontine member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | contact  |
| hands | PositiveSmallIntegerField | non | 1 |  | hands (shares)  |
| order | PositiveSmallIntegerField | non |  |  | order of payout  |
| guarantor | ForeignKey | non |  | omni_contacts.Contact | guarantor  |
| heir | CharField | non |  |  | heir (in case of death)  |
| joined_on | DateField | non |  |  | joined on  |
| entry_fee_paid | BooleanField | non | False |  | entry fee paid  |
| hands_received | PositiveSmallIntegerField | non | 0 |  | hands received  |
| is_active | BooleanField | non | True |  | is active  |
| status | CharField | non | active |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `tt_member_unique`.

## Officer — officer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| role | CharField | oui |  |  | role  |
| since | DateField | oui |  |  | since  |
| until | DateField | non |  |  | until  |

## Session — session

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| n | PositiveSmallIntegerField | oui |  |  | no.  |
| date | DateField | oui |  |  | date  |
| host | ForeignKey | non |  | omni_tontines.TontineMember | host  |
| venue | CharField | non |  |  | venue  |
| beneficiary | ForeignKey | non |  | omni_tontines.TontineMember | beneficiary  |
| winning_bid | DecimalField | non | 0 |  | winning bid (auction)  |
| pot | DecimalField | non | 0 |  | amount due to the beneficiary  |
| collected | DecimalField | non | 0 |  | contributions collected  |
| penalties | DecimalField | non | 0 |  | penalties  |
| present | PositiveSmallIntegerField | non | 0 |  | present or represented  |
| minutes | TextField | non |  |  | minutes  |
| status | CharField | non | planned |  | status  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `tt_session_n`.

## Attendance — attendance

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| session | ForeignKey | oui |  | omni_tontines.Session | session  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| presence | CharField | non | present |  | presence  |
| proxy | CharField | non |  |  | represented by  |

Contrainte `tt_attendance_unique`.

## Contribution — contribution

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| session | ForeignKey | oui |  | omni_tontines.Session | session  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| amount | DecimalField | non | 0 |  | montant  |
| penalty | DecimalField | non | 0 |  | penalty  |
| late | BooleanField | non | False |  | late  |
| paid_on | DateField | oui |  |  | paid on  |
| method | CharField | non | cash |  | method  |
| reference | CharField | non |  |  | référence  |
| paid_by_guarantor | BooleanField | non | False |  | paid by the guarantor  |

Contrainte `tt_contribution_unique`.

## Penalty — penalty

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| session | ForeignKey | non |  | omni_tontines.Session | session  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| type | ForeignKey | non |  | omni_tontines.PenaltyType | type  |
| amount | DecimalField | non | 0 |  | montant  |
| reason | CharField | non |  |  | motif  |
| paid | BooleanField | non | False |  | paid  |
| waived | BooleanField | non | False |  | waived  |

## Debt — debt

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| session | ForeignKey | non |  | omni_tontines.Session | session  |
| kind | CharField | oui |  |  | type  |
| amount | DecimalField | non | 0 |  | amount owed  |
| settled | DecimalField | non | 0 |  | settled  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Bid — bid

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| session | ForeignKey | oui |  | omni_tontines.Session | session  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| amount | DecimalField | non | 0 |  | bid (discount given up)  |

## Payout — payout

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| session | OneToOneField | oui |  | omni_tontines.Session | session  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| gross | DecimalField | non | 0 |  | contributions collected  |
| bid | DecimalField | non | 0 |  | bid  |
| fee | DecimalField | non | 0 |  | house fee  |
| deductions | DecimalField | non | 0 |  | debts deducted  |
| net | DecimalField | non | 0 |  | net paid  |
| method | CharField | non | cash |  | method  |
| reference | CharField | non |  |  | référence  |
| paid_on | DateField | non |  |  | paid on  |
| paid_by | ForeignKey | non |  | auth.User | paid by  |
| status | CharField | non | due |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## HandTransfer — hand transfer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member giving up the hand  |
| to_contact | ForeignKey | oui |  | omni_contacts.Contact | new holder  |
| price | DecimalField | non | 0 |  | price agreed between them  |
| reason | CharField | non |  |  | motif  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## RankSwap — rank swap

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| first | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| second | ForeignKey | oui |  | omni_tontines.TontineMember | swaps with  |
| compensation | DecimalField | non | 0 |  | compensation paid by the first  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## FundMovement — fund movement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| date | DateField | oui |  |  | date  |
| kind | CharField | oui |  |  | type  |
| amount | DecimalField | non | 0 |  | amount (signed)  |
| member | ForeignKey | non |  | omni_tontines.TontineMember | member  |
| session | ForeignKey | non |  | omni_tontines.Session | session  |
| label | CharField | non |  |  | libellé  |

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
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| amount | DecimalField | non | 0 |  | montant  |
| rate | DecimalField | non | 0 |  | interest % for the loan  |
| interest | DecimalField | non | 0 |  | interest  |
| months | PositiveSmallIntegerField | non | 1 |  | duration (months)  |
| purpose | CharField | non |  |  | purpose  |
| guarantor | ForeignKey | non |  | omni_contacts.Contact | guarantor  |
| disbursed_on | DateField | non |  |  | disbursed on  |
| due_on | DateField | non |  |  | échéance  |
| repaid | DecimalField | non | 0 |  | repaid  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## LoanRepayment — loan repayment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | ForeignKey | oui |  | omni_tontines.Loan | loan  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| by_guarantor | BooleanField | non | False |  | paid by the guarantor  |

## AidRequest — aid request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| type | ForeignKey | oui |  | omni_tontines.AidType | type  |
| amount | DecimalField | non | 0 |  | montant  |
| event_date | DateField | oui |  |  | date of the event  |
| details | CharField | non |  |  | details  |
| document | CharField | non |  |  | pièce justificative  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## ClosureLine — closure line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| tontine | ForeignKey | oui |  | omni_tontines.Tontine | tontine  |
| member | ForeignKey | oui |  | omni_tontines.TontineMember | member  |
| contributed | DecimalField | non | 0 |  | contributed  |
| received | DecimalField | non | 0 |  | received  |
| fund_share | DecimalField | non | 0 |  | share of the cash box  |
| debts | DecimalField | non | 0 |  | debts left  |
| balance | DecimalField | non | 0 |  | to pay (+) or to collect (−)  |

Contrainte `tt_closure_unique`.
