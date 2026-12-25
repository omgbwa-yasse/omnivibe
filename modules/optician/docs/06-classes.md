# Dictionnaire de données — Opticien

Généré depuis `models.py`.


## EyePrescription — eye prescription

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
| prescriber | CharField | oui |  |  | ophthalmologist  |
| date | DateField | oui |  |  | date  |
| od_sphere | DecimalField | non |  |  | right sphere  |
| od_cylinder | DecimalField | non |  |  | right cylinder  |
| od_axis | PositiveSmallIntegerField | non |  |  | right axis (°)  |
| od_addition | DecimalField | non |  |  | right addition  |
| og_sphere | DecimalField | non |  |  | left sphere  |
| og_cylinder | DecimalField | non |  |  | left cylinder  |
| og_axis | PositiveSmallIntegerField | non |  |  | left axis (°)  |
| og_addition | DecimalField | non |  |  | left addition  |
| pupillary_distance | DecimalField | non |  |  | pupillary distance (mm)  |

## OpticalOrder — optical order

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
| customer | ForeignKey | oui |  | omni_contacts.Contact | customer  |
| prescription | ForeignKey | non |  | omni_optician.EyePrescription | prescription  |
| date | DateField | oui |  |  | date  |
| laboratory | ForeignKey | non |  | omni_contacts.Contact | lens laboratory  |
| promised_on | DateField | non |  |  | promised for  |
| insurer | ForeignKey | non |  | omni_contacts.Contact | insurer  |
| insurer_amount | DecimalField | non | 0 |  | insurer covers  |
| deposit | DecimalField | non | 0 |  | deposit paid  |
| total | DecimalField | non | 0 |  | total  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| ordered_at | DateTimeField | non |  |  | ordered at  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `optician_order_number`.

## OrderLine — order line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_optician.OpticalOrder | order  |
| kind | CharField | oui |  |  | type  |
| eye | CharField | non |  |  | eye  |
| product | ForeignKey | non |  | omni_products.Product | catalogue item  |
| description | CharField | oui |  |  | description  |
| quantity | DecimalField | non | 1 |  | quantity  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| stock_move_id | PositiveBigIntegerField | non |  |  | stock move id  |
