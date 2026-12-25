# Dictionnaire de données — Paiements

Généré depuis `models.py`.


## PaymentMethod — payment method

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
| kind | CharField | non | cash |  | type  |
| account | ForeignKey | non |  | omni_treasury.CashAccount | compte de trésorerie  |
| fee_rate | DecimalField | non | 0 |  | fee %  |
| fee_fixed | DecimalField | non | 0 |  | fixed fee  |
| requires_reference | BooleanField | non | False |  | operator reference required  |
| min_amount | DecimalField | non | 0 |  | minimum amount  |
| max_amount | DecimalField | non |  |  | maximum amount  |

Contrainte `uniq_payments_method_code`.

## Payment — payment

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
| direction | CharField | non | in |  | sens  |
| date | DateField | oui |  |  | date  |
| method | ForeignKey | oui |  | omni_payments.PaymentMethod | method  |
| amount | DecimalField | non | 0 |  | montant  |
| currency | CharField | non | XAF |  | devise  |
| fee | DecimalField | non | 0 |  | fee  |
| party | ForeignKey | non |  | omni_contacts.Contact | payer or payee  |
| reference | CharField | non |  |  | operator reference  |
| source | CharField | non |  |  | business module  |
| source_ref | CharField | non |  |  | business object  |
| label | CharField | non |  |  | libellé  |
| status | CharField | non | pending |  | statut  |
| status_reason | TextField | non |  |  | motif  |
| confirmed_at | DateTimeField | non |  |  | confirmed at  |
| refunded_amount | DecimalField | non | 0 |  | refunded  |
| movement_ref | CharField | non |  |  | mouvement de trésorerie  |
| receipt_number | CharField | non |  |  | receipt number  |
| batch | ForeignKey | non |  | omni_payments.PaymentBatch | batch  |

Contrainte `uniq_payments_payment_number`.

Contrainte `uniq_payments_receipt_number`.

Contrainte `uniq_payments_operator_reference`.

Contrainte `payments_amount_positive`.

Contrainte `payments_refund_le_amount`.

## PaymentAllocation — allocation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| payment | ForeignKey | oui |  | omni_payments.Payment | payment  |
| source | CharField | oui |  |  | business module  |
| source_ref | CharField | oui |  |  | business object  |
| label | CharField | non |  |  | document  |
| amount | DecimalField | non | 0 |  | montant  |

Contrainte `payments_allocation_positive`.

Contrainte `uniq_payments_allocation_document`.

## PaymentBatch — payment batch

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
| label | CharField | oui |  |  | libellé  |
| date | DateField | oui |  |  | date  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | motif  |
| confirmed_at | DateTimeField | non |  |  | confirmed at  |

Contrainte `uniq_payments_batch_number`.

## Refund — refund

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| payment | ForeignKey | oui |  | omni_payments.Payment | payment  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| reason | TextField | oui |  |  | motif  |
| movement_ref | CharField | non |  |  | mouvement de trésorerie  |

Contrainte `payments_refund_positive`.
