# Dictionnaire de données — Laboratoire

Généré depuis `models.py`.


## LabTest — lab test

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
| section | CharField | oui |  |  | section  |
| specimen | CharField | non | blood |  | specimen  |
| unit | CharField | non |  |  | unit  |
| ref_low | DecimalField | non |  |  | reference low  |
| ref_high | DecimalField | non |  |  | reference high  |
| critical_low | DecimalField | non |  |  | critical low  |
| critical_high | DecimalField | non |  |  | critical high  |
| ref_text | CharField | non |  |  | expected result (text)  |
| price | DecimalField | non | 0 |  | price  |
| turnaround_hours | PositiveSmallIntegerField | non | 24 |  | turnaround (hours)  |

Contrainte `laboratory_test_code`.

## LabRequest — lab request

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
| patient | ForeignKey | oui |  | omni_contacts.Contact | patient  |
| prescriber | CharField | non |  |  | prescriber  |
| requested_on | DateField | oui |  |  | requested on  |
| priority | CharField | non | routine |  | priority  |
| clinical_info | TextField | non |  |  | clinical information  |
| fasting | BooleanField | non | False |  | fasting  |
| collected_at | DateTimeField | non |  |  | collected at  |
| due_at | DateTimeField | non |  |  | results due at  |
| validated_at | DateTimeField | non |  |  | validated at  |
| validated_by | ForeignKey | non |  | auth.User | validated by  |
| conclusion | TextField | non |  |  | biologist conclusion  |
| total | DecimalField | non | 0 |  | total  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `laboratory_request_number`.

## LabResult — lab result

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| request | ForeignKey | oui |  | omni_laboratory.LabRequest | request  |
| test | ForeignKey | oui |  | omni_laboratory.LabTest | test  |
| value | DecimalField | non |  |  | value  |
| text_value | CharField | non |  |  | result (text)  |
| unit | CharField | non |  |  | unit  |
| reference | CharField | non |  |  | reference range  |
| flag | CharField | non |  |  | flag  |
| price | DecimalField | non | 0 |  | price  |
| comment | CharField | non |  |  | comment  |

Contrainte `laboratory_result_once`.
