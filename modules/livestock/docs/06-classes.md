# Dictionnaire de données — Élevage

Généré depuis `models.py`.


## Species — species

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
| gestation_days | PositiveSmallIntegerField | non | 0 |  | gestation / incubation (days)  |
| managed_as | CharField | non | animal |  | managed as  |

Contrainte `uniq_ls_species_code`.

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
| tag | CharField | oui |  |  | identification (ear tag)  |
| species | ForeignKey | oui |  | omni_livestock.Species | species  |
| breed | CharField | non |  |  | breed  |
| sex | CharField | oui |  |  | sex  |
| born_on | DateField | non |  |  | born on  |
| mother | ForeignKey | non |  | omni_livestock.Animal | mother  |
| father | ForeignKey | non |  | omni_livestock.Animal | father  |
| origin | CharField | non | born |  | origin  |
| pen | CharField | non |  |  | pen / pasture  |
| status | CharField | non | alive |  | status  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `ls_animal_tag`.

## Batch — batch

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
| species | ForeignKey | oui |  | omni_livestock.Species | species  |
| placed_on | DateField | oui |  |  | placed on  |
| initial_count | PositiveIntegerField | oui |  |  | initial count  |
| count | PositiveIntegerField | non | 0 |  | count  |
| chick_cost | DecimalField | non | 0 |  | purchase cost  |
| house | CharField | non |  |  | house  |
| status | CharField | non | active |  | status  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `ls_batch_code`.

## Weighing — weighing

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| animal | ForeignKey | non |  | omni_livestock.Animal | animal  |
| batch | ForeignKey | non |  | omni_livestock.Batch | batch  |
| date | DateField | oui |  |  | date  |
| weight_kg | DecimalField | oui |  |  | weight (kg, average for a batch)  |

## Treatment — treatment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| animal | ForeignKey | non |  | omni_livestock.Animal | animal  |
| batch | ForeignKey | non |  | omni_livestock.Batch | batch  |
| date | DateField | oui |  |  | date  |
| kind | CharField | oui |  |  | kind  |
| product | ForeignKey | non |  | omni_products.Product | product  |
| product_name | CharField | non |  |  | product name  |
| dose | DecimalField | non | 0 |  | dose  |
| vet | CharField | non |  |  | veterinarian / prescription  |
| meat_withdrawal_days | PositiveSmallIntegerField | non | 0 |  | meat withdrawal days  |
| milk_withdrawal_days | PositiveSmallIntegerField | non | 0 |  | milk withdrawal days  |
| egg_withdrawal_days | PositiveSmallIntegerField | non | 0 |  | egg withdrawal days  |

## Breeding — breeding

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| female | ForeignKey | oui |  | omni_livestock.Animal | female  |
| male | ForeignKey | non |  | omni_livestock.Animal | male  |
| method | CharField | non | nat |  | method  |
| served_on | DateField | oui |  |  | served on  |
| expected_on | DateField | non |  |  | expected on  |
| born_count | PositiveSmallIntegerField | non | 0 |  | born count  |
| status | CharField | non | served |  | status  |
| status_reason | TextField | non |  |  | status reason  |

## Feeding — feeding

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| batch | ForeignKey | non |  | omni_livestock.Batch | batch  |
| pen | CharField | non |  |  | pen  |
| date | DateField | oui |  |  | date  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| quantity_kg | DecimalField | non | 0 |  | quantity kg  |
| cost | DecimalField | non | 0 |  | cost  |

## Mortality — mortality

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| batch | ForeignKey | oui |  | omni_livestock.Batch | batch  |
| date | DateField | oui |  |  | date  |
| count | PositiveIntegerField | oui |  |  | count  |
| cause | CharField | non |  |  | cause  |

## Sale — sale

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| buyer | ForeignKey | oui |  | omni_contacts.Contact | buyer  |
| date | DateField | oui |  |  | date  |
| animal | ForeignKey | non |  | omni_livestock.Animal | animal  |
| batch | ForeignKey | non |  | omni_livestock.Batch | batch  |
| count | PositiveIntegerField | non | 1 |  | count  |
| weight_kg | DecimalField | non | 0 |  | weight kg  |
| amount | DecimalField | non | 0 |  | amount  |
| slaughter | BooleanField | non | True |  | for slaughter  |
| invoice_number | CharField | non |  |  | invoice number  |
