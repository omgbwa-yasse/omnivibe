# Dictionnaire de données — Clinique vétérinaire

Généré depuis `models.py`.


## Animal — animal

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| owner | ForeignKey | oui |  | omni_contacts.Contact | owner  |
| name | CharField | oui |  |  | nom  |
| species | CharField | oui |  |  | species  |
| breed | CharField | non |  |  | breed  |
| sex | CharField | non |  |  | sex  |
| birth_date | DateField | non |  |  | birth date  |
| microchip | CharField | non |  |  | microchip (ISO 11784)  |
| weight | DecimalField | non |  |  | weight (kg)  |
| deceased_on | DateField | non |  |  | deceased on  |

Contrainte `vet_microchip_unique`.

## Visit — visit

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
| animal | ForeignKey | oui |  | omni_veterinary.Animal | animal  |
| date | DateField | oui |  |  | date  |
| reason | TextField | oui |  |  | reason for visit  |
| weight | DecimalField | non |  |  | weight (kg)  |
| temperature | DecimalField | non |  |  | temperature (°C)  |
| examination | TextField | non |  |  | clinical examination  |
| diagnosis | TextField | non |  |  | diagnosis  |
| total | DecimalField | non | 0 |  | total  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `vet_visit_number`.

## VisitLine — visit line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| visit | ForeignKey | oui |  | omni_veterinary.Visit | visit  |
| product | ForeignKey | non |  | omni_products.Product | medicine or product  |
| description | CharField | oui |  |  | description  |
| quantity | DecimalField | non | 1 |  | quantity  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| stock_move_id | PositiveBigIntegerField | non |  |  | stock move id  |

## Vaccination — vaccination

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| animal | ForeignKey | oui |  | omni_veterinary.Animal | animal  |
| vaccine | CharField | oui |  |  | vaccine  |
| batch | CharField | non |  |  | batch  |
| date | DateField | oui |  |  | date  |
| booster_months | PositiveSmallIntegerField | non | 12 |  | booster after (months)  |
| next_due | DateField | non |  |  | next booster  |
