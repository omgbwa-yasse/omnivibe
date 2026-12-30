# Dictionnaire de données — Public tenders

Généré depuis `models.py`.


## RuleSet — rules of a country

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
| country | CharField | non |  |  | pays  |
| source | TextField | non |  |  | legal source  |
| checked | BooleanField | non | False |  | checked by the company  |
| bid_bond_extra_days | PositiveSmallIntegerField | non | 30 |  | bid bond: days beyond the validity of the bids  |
| performance_min | DecimalField | non | 0 |  | performance bond: minimum (%)  |
| performance_max | DecimalField | non | 100 |  | performance bond: maximum (%)  |
| performance_days | PositiveSmallIntegerField | non | 20 |  | performance bond: days to provide it  |
| retention_max | DecimalField | non | 10 |  | retention: maximum (%)  |
| advance_max | DecimalField | non | 20 |  | advance: maximum for works and services (%)  |
| advance_max_supplies | DecimalField | non | 40 |  | advance: maximum for supplies (%)  |
| advance_from | DecimalField | non | 40 |  | advance: recovered from (% done)  |
| advance_to | DecimalField | non | 80 |  | advance: fully recovered at (% done)  |
| penalty_rate | DecimalField | non | 0.5 |  | late penalty per day (per thousand)  |
| penalty_days | PositiveSmallIntegerField | non | 30 |  | days at the first penalty rate  |
| penalty_rate_after | DecimalField | non | 1 |  | late penalty per day afterwards (per thousand)  |
| penalty_max | DecimalField | non | 10 |  | penalties: maximum (%)  |
| appeal_before_opening | PositiveSmallIntegerField | non | 14 |  | appeal on the file: working days before the opening  |
| appeal_opening | PositiveSmallIntegerField | non | 3 |  | appeal on the opening: working days  |
| appeal_technical | PositiveSmallIntegerField | non | 3 |  | appeal on the technical review: working days  |
| appeal_result | PositiveSmallIntegerField | non | 5 |  | appeal on the result: working days  |

Contrainte `uniq_pt_ruleset_code`.

## PublicHoliday — public holiday

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | nom  |
| date | DateField | oui |  |  | date  |
| yearly | BooleanField | non | False |  | same date every year  |

## PieceType — type of document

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
| section | CharField | non | admin |  | envelope  |
| category | CharField | non |  |  | only for  |
| mandatory | BooleanField | non | True |  | mandatory  |
| validity_months | PositiveSmallIntegerField | non |  |  | validity (months)  |
| days_before | PositiveSmallIntegerField | non | 3 |  | ready N days before the deadline  |
| description | TextField | non |  |  | description  |

Contrainte `uniq_pt_piecetype_code`.

## Criterion — decision criterion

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
| weight | PositiveSmallIntegerField | non | 1 |  | weight  |
| eliminatory | BooleanField | non | False |  | eliminatory at 0  |
| description | TextField | non |  |  | description  |

Contrainte `uniq_pt_criterion_code`.

## LossReason — reason of a loss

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

Contrainte `uniq_pt_lossreason_code`.

## Buyer — buyer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | nom  |
| kind | CharField | non | state |  | type  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| region | CharField | non |  |  | region  |
| website | CharField | non |  |  | website  |
| notes | TextField | non |  |  | notes  |

## Watch — alert

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | nom  |
| user | ForeignKey | non |  | auth.User | person  |
| keywords | CharField | non |  |  | words (one is enough) — Séparées par des virgules. |
| excluded | CharField | non |  |  | excluded words — Séparées par des virgules. |
| category | CharField | non |  |  | catégorie  |
| region | CharField | non |  |  | region  |
| min_amount | DecimalField | non | 0 |  | minimum amount  |
| is_active | BooleanField | non | True |  | actif  |

## Notice — notice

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
| reference | CharField | oui |  |  | reference of the buyer  |
| title | CharField | oui |  |  | objet  |
| buyer | ForeignKey | oui |  | omni_public_tenders.Buyer | buyer  |
| procedure | CharField | non | open |  | procedure  |
| category | CharField | non | supplies |  | catégorie  |
| region | CharField | non |  |  | region  |
| funding | CharField | non |  |  | funding  |
| published_on | DateField | non |  |  | published on  |
| deadline | DateTimeField | oui |  |  | deadline for the bids  |
| opening_at | DateTimeField | non |  |  | opening of the bids  |
| place | CharField | non |  |  | place of deposit  |
| online | BooleanField | non | False |  | online deposit  |
| url | CharField | non |  |  | web page  |
| amount | DecimalField | non | 0 |  | estimated amount  |
| bid_bond | DecimalField | non | 0 |  | bid bond required  |
| file_price | DecimalField | non | 0 |  | price of the file  |
| validity_days | PositiveSmallIntegerField | non | 90 |  | validity of the bids (days)  |
| summary | TextField | non |  |  | résumé  |
| status | CharField | non | new |  | statut  |
| status_reason | CharField | non |  |  | motif  |

Contrainte `pt_notice_once`.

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
| notice | ForeignKey | oui |  | omni_public_tenders.Notice | notice  |
| code | CharField | oui |  |  | lot  |
| title | CharField | oui |  |  | objet  |
| amount | DecimalField | non | 0 |  | estimated amount  |
| bid_bond | DecimalField | non | 0 |  | bid bond required  |

Contrainte `pt_lot_once`.

## Bid — réponse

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
| notice | ForeignKey | oui |  | omni_public_tenders.Notice | notice  |
| title | CharField | non |  |  | titre  |
| manager | ForeignKey | non |  | auth.User | person in charge  |
| rules | ForeignKey | non |  | omni_public_tenders.RuleSet | applicable rules  |
| all_lots | BooleanField | non | True |  | answers every lot  |
| score | DecimalField | non |  |  | score (out of 100)  |
| asked_by | ForeignKey | non |  | auth.User | decision asked by  |
| decided_by | ForeignKey | non |  | auth.User | decided by  |
| decided_at | DateTimeField | non |  |  | decided at  |
| overhead_rate | DecimalField | non | 0 |  | overheads (%)  |
| discount_rate | DecimalField | non | 0 |  | discount (%)  |
| tax_rate | DecimalField | non | 0 |  | tax rate (%)  |
| total_cost | DecimalField | non | 0 |  | total cost  |
| total | DecimalField | non | 0 |  | total excluding tax  |
| total_incl | DecimalField | non | 0 |  | total including tax  |
| margin_rate | DecimalField | non | 0 |  | margin (%)  |
| margin_reason | CharField | non |  |  | why the margin is accepted  |
| strategy | TextField | non |  |  | strategy and points to watch  |
| submitted_at | DateTimeField | non |  |  | submitted at  |
| receipt | CharField | non |  |  | receipt number  |
| opened_on | DateField | non |  |  | bids opened on  |
| result_on | DateField | non |  |  | result published on  |
| loss_reason | ForeignKey | non |  | omni_public_tenders.LossReason | reason of the loss  |
| lessons | TextField | non |  |  | lessons learned  |
| status | CharField | non | study |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## BidLot — lot answered

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| lot | ForeignKey | oui |  | omni_public_tenders.Lot | lot  |

Contrainte `pt_bidlot_once`.

## Assessment — assessment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| criterion | ForeignKey | oui |  | omni_public_tenders.Criterion | criterion  |
| score | PositiveSmallIntegerField | non |  |  | score (0 to 5)  |
| comment | CharField | non |  |  | commentaire  |

Contrainte `pt_assessment_once`.

## VaultDocument — document of the vault

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| title | CharField | oui |  |  | titre  |
| kind | CharField | non | certificate |  | type  |
| type | ForeignKey | non |  | omni_public_tenders.PieceType | type of document  |
| issuer | CharField | non |  |  | issued by  |
| reference | CharField | non |  |  | référence  |
| issued_on | DateField | non |  |  | issued on  |
| expires_on | DateField | non |  |  | valable jusqu'au  |
| owner | ForeignKey | non |  | auth.User | renewed by  |
| notes | TextField | non |  |  | notes  |
| alerted_on | DateField | non |  |  | alerted on  |

## PastProject — référence

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| title | CharField | oui |  |  | objet  |
| client | CharField | oui |  |  | client  |
| category | CharField | non | supplies |  | catégorie  |
| amount | DecimalField | non | 0 |  | montant  |
| started_on | DateField | non |  |  | début  |
| ended_on | DateField | non |  |  | fin  |
| role | CharField | non |  |  | role  |
| proof | ForeignKey | non |  | omni_public_tenders.VaultDocument | proof  |
| description | TextField | non |  |  | description  |

## KeyPerson — key person

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | nom  |
| job | CharField | oui |  |  | position  |
| diploma | CharField | non |  |  | diploma  |
| years | PositiveSmallIntegerField | non | 0 |  | years of experience  |
| cv | ForeignKey | non |  | omni_public_tenders.VaultDocument | CV  |
| consent_on | DateField | non |  |  | agreement of the person on  |

## Piece — document of the file

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| type | ForeignKey | non |  | omni_public_tenders.PieceType | type of document  |
| section | CharField | non | admin |  | envelope  |
| order | PositiveSmallIntegerField | non | 0 |  | order  |
| title | CharField | oui |  |  | titre  |
| mandatory | BooleanField | non | True |  | mandatory  |
| assignee | ForeignKey | non |  | auth.User | person in charge  |
| due_on | DateField | non |  |  | échéance  |
| vault | ForeignKey | non |  | omni_public_tenders.VaultDocument | document of the vault  |
| notes | TextField | non |  |  | notes  |
| prepared_by | ForeignKey | non |  | auth.User | prepared by  |
| status | CharField | non | todo |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| alerted_on | DateField | non |  |  | alerted on  |

## Question — question to the buyer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| title | CharField | oui |  |  | question  |
| asked_on | DateField | non |  |  | sent on  |
| answer | TextField | non |  |  | answer  |
| answered_on | DateField | non |  |  | answered on  |

## PriceLine — price line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| lot | ForeignKey | non |  | omni_public_tenders.Lot | lot  |
| code | CharField | non |  |  | item no.  |
| order | PositiveIntegerField | non | 0 |  | order  |
| label | CharField | oui |  |  | description  |
| unit | CharField | non |  |  | unité  |
| quantity | DecimalField | non | 1 |  | quantité  |
| unit_cost | DecimalField | non | 0 |  | unit cost  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| total_cost | DecimalField | non | 0 |  | total cost  |
| total | DecimalField | non | 0 |  | total  |

## Partner — tiers

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| contact | ForeignKey | non |  | omni_contacts.Contact | company — Empty for our own company. |
| role | CharField | non | member |  | role  |
| joint | BooleanField | non | True |  | jointly and severally liable  |
| share | DecimalField | non | 0 |  | share (%)  |
| tasks | CharField | non |  |  | services provided  |
| agreement_on | DateField | non |  |  | group agreement signed on  |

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
| kind | CharField | non | bid |  | type  |
| bid | ForeignKey | non |  | omni_public_tenders.Bid | réponse  |
| contract | ForeignKey | non |  | omni_public_tenders.Contract | public contract  |
| bank | CharField | oui |  |  | bank or insurer  |
| reference | CharField | non |  |  | référence  |
| amount | DecimalField | non | 0 |  | montant  |
| fees | DecimalField | non | 0 |  | fees  |
| issued_on | DateField | non |  |  | issued on  |
| expires_on | DateField | non |  |  | valable jusqu'au  |
| released_on | DateField | non |  |  | released on  |
| status | CharField | non | requested |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| alerted_on | DateField | non |  |  | alerted on  |

## Competitor — bid read at the opening

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| name | CharField | oui |  |  | bidder  |
| ours | BooleanField | non | False |  | our bid  |
| amount | DecimalField | non | 0 |  | amount read (including tax)  |
| technical_score | DecimalField | non |  |  | technical score  |
| rank | PositiveSmallIntegerField | non |  |  | rank  |
| winner | BooleanField | non | False |  | winner  |
| notes | CharField | non |  |  | remarks (rejection, reservations)  |

## Appeal — appeal

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| bid | ForeignKey | oui |  | omni_public_tenders.Bid | réponse  |
| stage | CharField | non | result |  | stage  |
| title | CharField | oui |  |  | objet  |
| facts | TextField | non |  |  | facts and breach of the rules  |
| addressee | CharField | non |  |  | addressed to  |
| limit_on | DateField | non |  |  | last day to send it  |
| sent_on | DateField | non |  |  | sent on  |
| late | BooleanField | non | False |  | sent after the limit  |
| decision | TextField | non |  |  | decision received  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| alerted_on | DateField | non |  |  | alerted on  |

## Contract — public contract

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
| reference | CharField | non |  |  | reference of the buyer  |
| title | CharField | oui |  |  | objet  |
| bid | ForeignKey | non |  | omni_public_tenders.Bid | réponse  |
| buyer | ForeignKey | oui |  | omni_public_tenders.Buyer | buyer  |
| rules | ForeignKey | non |  | omni_public_tenders.RuleSet | applicable rules  |
| category | CharField | non | supplies |  | catégorie  |
| manager | ForeignKey | non |  | auth.User | person in charge  |
| amount | DecimalField | non | 0 |  | initial amount including tax  |
| signed_on | DateField | non |  |  | signed on  |
| notified_on | DateField | non |  |  | notified on  |
| duration_days | PositiveIntegerField | non | 0 |  | duration (days)  |
| warranty_months | PositiveSmallIntegerField | non | 12 |  | warranty (months)  |
| advance_rate | DecimalField | non | 0 |  | advance (%)  |
| retention_rate | DecimalField | non | 0 |  | retention (%)  |
| start_on | DateField | non |  |  | start order on  |
| end_on | DateField | non |  |  | contractual end  |
| current_amount | DecimalField | non | 0 |  | amount with amendments  |
| provisional_on | DateField | non |  |  | provisional acceptance on  |
| final_on | DateField | non |  |  | final acceptance on  |
| status | CharField | non | awarded |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| alerted_on | DateField | non |  |  | alerted on  |

## Amendment — amendment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contract | ForeignKey | oui |  | omni_public_tenders.Contract | public contract  |
| title | CharField | oui |  |  | objet  |
| amount_change | DecimalField | non | 0 |  | change of the amount (including tax)  |
| days_change | IntegerField | non | 0 |  | change of the duration (days)  |
| signed_on | DateField | non |  |  | signed on — Counts once it is signed. |

## ServiceOrder — service order

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contract | ForeignKey | oui |  | omni_public_tenders.Contract | public contract  |
| kind | CharField | non | start |  | type  |
| reference | CharField | non |  |  | référence  |
| effective_on | DateField | oui |  |  | effective on  |
| description | TextField | non |  |  | description  |

## Statement — statement of work

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contract | ForeignKey | oui |  | omni_public_tenders.Contract | public contract  |
| number | CharField | non |  |  | numéro  |
| is_advance | BooleanField | non | False |  | advance  |
| period_end | DateField | oui |  |  | work done until  |
| gross | DecimalField | non | 0 |  | amount of the period including tax  |
| retention | DecimalField | non | 0 |  | retention  |
| advance_recovered | DecimalField | non | 0 |  | advance recovered  |
| penalties | DecimalField | non | 0 |  | pénalités  |
| net | DecimalField | non | 0 |  | net to be paid  |
| sent_on | DateField | non |  |  | sent on  |
| approved_on | DateField | non |  |  | approved on  |
| paid_on | DateField | non |  |  | paid on  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## Acceptance — acceptance

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contract | ForeignKey | oui |  | omni_public_tenders.Contract | public contract  |
| kind | CharField | non | provisional |  | type  |
| held_on | DateField | oui |  |  | held on  |
| pronounced | BooleanField | non | True |  | pronounced  |
| reserves | TextField | non |  |  | reservations  |
| reserves_until | DateField | non |  |  | reservations to be lifted before  |
| lifted_on | DateField | non |  |  | reservations lifted on  |
