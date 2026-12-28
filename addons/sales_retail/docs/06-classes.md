# Dictionnaire de données — Commerce de détail

Généré depuis `models.py`.


## Packaging — packaging

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| name | CharField | oui |  |  | nom  |
| units | DecimalField | non | 1 |  | base units contained  |
| sale_price | DecimalField | non | 0 |  | price of the packaging  |
| barcode | CharField | non |  |  | code-barres  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `retail_packaging_name`.

Contrainte `retail_packaging_barcode`.

Contrainte `retail_packaging_units`.

## CustomerCredit — customer credit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| limit | DecimalField | non | 0 |  | credit limit  |
| days | PositiveIntegerField | non | 30 |  | payment within (days)  |
| blocked | BooleanField | non | False |  | blocked  |
| notes | CharField | non |  |  | notes  |

Contrainte `retail_credit_customer`.

## Preorder — preorder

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
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| quantity | DecimalField | non | 1 |  | quantité  |
| unit_price | DecimalField | non | 0 |  | agreed unit price  |
| deposit | DecimalField | non | 0 |  | deposit paid  |
| expected_on | DateField | non |  |  | expected on  |
| invoice_id | PositiveBigIntegerField | non |  |  | invoice id  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## SupplierReturn — supplier return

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
| supplier | ForeignKey | oui |  | omni_contacts.Contact | supplier  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| quantity | DecimalField | non | 0 |  | quantité  |
| unit_cost | DecimalField | non | 0 |  | unit cost  |
| reason | CharField | non | unsold |  | motif  |
| credit_reference | CharField | non |  |  | supplier credit note  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | motif  |
