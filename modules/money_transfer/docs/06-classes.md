# Dictionnaire de données — Transfert d'argent et change

Généré depuis `models.py`.


## Currency — currency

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
| for_exchange | BooleanField | non | True |  | traded at the exchange counter  |
| min_amount | DecimalField | non | 0 |  | minimum per operation  |
| max_amount | DecimalField | non | 0 |  | maximum per operation  |

Contrainte `uniq_mt_currency_code`.

## TransferPurpose — transfer purpose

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
| requires_proof | BooleanField | non | False |  | proof required  |

Contrainte `uniq_mt_purpose_code`.

## IdDocumentType — id document type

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
| validity_years | PositiveSmallIntegerField | non | 10 |  | validity (years)  |

Contrainte `uniq_mt_iddoc_code`.

## Agent — agent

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
| country | CharField | oui |  |  | country (ISO)  |
| city | CharField | non |  |  | ville  |
| kind | CharField | non | branch |  | type  |
| parent | ForeignKey | non |  | omni_money_transfer.Agent | master agent  |
| license_number | CharField | non |  |  | licence number  |
| contract_start | DateField | non |  |  | contract start  |
| contract_end | DateField | non |  |  | contract end  |
| contact_person | CharField | non |  |  | contact person  |
| phone | CharField | non |  |  | téléphone  |
| commission_share | DecimalField | non | 0 |  | share of the fee for the agent %  |
| daily_send_limit | DecimalField | non | 0 |  | daily sending limit  |
| can_send | BooleanField | non | True |  | can send  |
| can_pay | BooleanField | non | True |  | can pay  |
| can_exchange | BooleanField | non | False |  | exchange counter  |
| is_active | BooleanField | non | True |  | actif  |
| status | CharField | non | active |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mt_agent_code`.

## Correspondent — correspondent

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
| country | CharField | oui |  |  | country (ISO)  |
| settlement_currency | CharField | non | XAF |  | devise  |
| settlement_account | CharField | non |  |  | settlement account  |
| fee_share | DecimalField | non | 0 |  | share of the fee for the correspondent %  |

Contrainte `uniq_mt_correspondent_code`.

## Float — float

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agent | ForeignKey | oui |  | omni_money_transfer.Agent | agent  |
| currency | CharField | non | XAF |  | devise  |
| balance | DecimalField | non | 0 |  | balance  |
| low_alert | DecimalField | non | 0 |  | alert below  |
| high_alert | DecimalField | non | 0 |  | alert above  |

Contrainte `mt_float_unique`.

## FloatMovement — float movement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| float | ForeignKey | oui |  | omni_money_transfer.Float | float  |
| kind | CharField | oui |  |  | type  |
| amount | DecimalField | oui |  |  | amount (signed)  |
| balance_after | DecimalField | non | 0 |  | balance after  |
| reference | CharField | non |  |  | référence  |

## FloatRequest — float request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agent | ForeignKey | oui |  | omni_money_transfer.Agent | agent  |
| currency | CharField | non | XAF |  | devise  |
| direction | CharField | non | supply |  | sens  |
| amount | DecimalField | non | 0 |  | montant  |
| reason | CharField | non |  |  | motif  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |

## TillCount — till count

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agent | ForeignKey | oui |  | omni_money_transfer.Agent | agent  |
| currency | CharField | non | XAF |  | devise  |
| date | DateField | oui |  |  | date  |
| expected | DecimalField | non | 0 |  | expected  |
| counted | DecimalField | non | 0 |  | compté  |
| difference | DecimalField | non | 0 |  | écart  |
| note | CharField | non |  |  | explanation  |
| status | CharField | non | counted |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mt_count_once`.

## Corridor — corridor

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
| from_country | CharField | oui |  |  | from country  |
| to_country | CharField | oui |  |  | to country  |
| send_currency | CharField | non | XAF |  | devise  |
| receive_currency | CharField | oui |  |  | receive currency  |
| correspondent | ForeignKey | non |  | omni_money_transfer.Correspondent | correspondent  |
| max_per_transfer | DecimalField | non | 0 |  | maximum per transfer  |
| max_per_day | DecimalField | non | 0 |  | maximum per sender per day  |
| max_per_month | DecimalField | non | 0 |  | maximum per sender per month  |
| payout_methods | CharField | non | cash |  | payout methods — Comma-separated: cash, mobile, account |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `mt_corridor_code`.

## FeeBand — fee band

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| corridor | ForeignKey | oui |  | omni_money_transfer.Corridor | corridor  |
| up_to | DecimalField | non | 0 |  | amount up to  |
| fixed | DecimalField | non | 0 |  | fixed fee  |
| percent | DecimalField | non | 0 |  | fee %  |

## ExchangeRate — exchange rate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| base | CharField | oui |  |  | base currency  |
| quote | CharField | oui |  |  | quote currency  |
| mid | DecimalField | oui |  |  | mid rate  |
| buy_margin | DecimalField | non | 0 |  | buy margin %  |
| sell_margin | DecimalField | non | 0 |  | sell margin %  |
| valid_from | DateTimeField | oui |  |  | valable du  |
| published_by | ForeignKey | non |  | auth.User | published by  |

## Transfer — transfer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | MTCN  |
| corridor | ForeignKey | oui |  | omni_money_transfer.Corridor | corridor  |
| send_agent | ForeignKey | oui |  | omni_money_transfer.Agent | send agent  |
| pay_agent | ForeignKey | non |  | omni_money_transfer.Agent | pay agent  |
| sender | ForeignKey | oui |  | omni_contacts.Contact | sender  |
| sender_id_type | ForeignKey | non |  | omni_money_transfer.IdDocumentType | sender ID document  |
| sender_id_number | CharField | non |  |  | sender ID number  |
| receiver_name | CharField | oui |  |  | receiver  |
| receiver_phone | CharField | oui |  |  | receiver phone  |
| receiver_country | CharField | non |  |  | receiver country  |
| receiver_relation | CharField | non |  |  | relationship to the sender  |
| receiver_id_number | CharField | non |  |  | receiver ID document  |
| payout_method | CharField | non | cash |  | payout method  |
| payout_account | CharField | non |  |  | mobile number or account  |
| purpose_type | ForeignKey | non |  | omni_money_transfer.TransferPurpose | purpose  |
| purpose | CharField | non |  |  | purpose details  |
| funds_origin | CharField | non |  |  | origin of funds  |
| amount | DecimalField | non | 0 |  | amount sent  |
| fee | DecimalField | non | 0 |  | fee  |
| rate | DecimalField | non | 1 |  | rate applied  |
| payout_amount | DecimalField | non | 0 |  | amount to pay  |
| refunded | DecimalField | non | 0 |  | refunded  |
| secret_hash | CharField | oui |  |  | secret hash  |
| aml_alerts | JSONField | non |  |  | aml alerts  |
| payment_number | CharField | non |  |  | payment number  |
| sent_at | DateTimeField | non |  |  | sent at  |
| expires_on | DateField | non |  |  | expires on  |
| paid_at | DateTimeField | non |  |  | paid at  |
| blocked | BooleanField | non | False |  | payout blocked  |
| settlement | ForeignKey | non |  | omni_money_transfer.Settlement | settlement  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mt_transfer_positive`.

## TransferAmendment — transfer amendment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| transfer | ForeignKey | oui |  | omni_money_transfer.Transfer | transfer  |
| new_receiver_name | CharField | oui |  |  | new receiver  |
| new_receiver_phone | CharField | non |  |  | new receiver phone  |
| old_receiver_name | CharField | oui |  |  | previous receiver  |
| reason | CharField | oui |  |  | motif  |
| fee | DecimalField | non | 0 |  | amendment fee  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## PayoutAttempt — payout attempt

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| transfer | ForeignKey | oui |  | omni_money_transfer.Transfer | transfer  |
| agent | ForeignKey | oui |  | omni_money_transfer.Agent | agent  |
| success | BooleanField | oui |  |  | success  |
| detail | CharField | non |  |  | detail  |

## SavedReceiver — saved receiver

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| sender | ForeignKey | oui |  | omni_contacts.Contact | sender  |
| name | CharField | oui |  |  | nom  |
| phone | CharField | oui |  |  | téléphone  |
| country | CharField | oui |  |  | country (ISO)  |
| relation | CharField | non |  |  | relationship to the sender  |

Contrainte `mt_saved_receiver`.

## Exchange — exchange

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
| agent | ForeignKey | oui |  | omni_money_transfer.Agent | agent  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| side | CharField | oui |  |  | the bureau  |
| foreign_currency | CharField | oui |  |  | foreign currency  |
| foreign_amount | DecimalField | non | 0 |  | foreign amount  |
| rate | DecimalField | non | 0 |  | rate applied  |
| local_amount | DecimalField | non | 0 |  | local amount  |
| margin | DecimalField | non | 0 |  | margin earned  |
| id_document_type | ForeignKey | non |  | omni_money_transfer.IdDocumentType | ID document  |
| id_document_number | CharField | non |  |  | ID number  |
| purpose | CharField | non |  |  | purpose (travel, studies, care…)  |
| status | CharField | non | done |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## CommissionStatement — commission statement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| agent | ForeignKey | oui |  | omni_money_transfer.Agent | agent  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | vers  |
| transfers | PositiveIntegerField | non | 0 |  | transfers  |
| exchanges | PositiveIntegerField | non | 0 |  | exchange operations  |
| total | DecimalField | non | 0 |  | commission  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `mt_statement_period`.

## CommissionLine — commission line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| statement | ForeignKey | oui |  | omni_money_transfer.CommissionStatement | statement  |
| transfer | ForeignKey | non |  | omni_money_transfer.Transfer | transfer  |
| exchange | ForeignKey | non |  | omni_money_transfer.Exchange | exchange  |
| role | CharField | oui |  |  | role  |
| base | DecimalField | non | 0 |  | base  |
| amount | DecimalField | non | 0 |  | commission  |

## Settlement — settlement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| correspondent | ForeignKey | oui |  | omni_money_transfer.Correspondent | correspondent  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | vers  |
| count | PositiveIntegerField | non | 0 |  | transfers  |
| principal | DecimalField | non | 0 |  | principal paid out  |
| fee_due | DecimalField | non | 0 |  | fee share due  |
| net | DecimalField | non | 0 |  | net to transfer  |
| reference | CharField | non |  |  | bank reference  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
