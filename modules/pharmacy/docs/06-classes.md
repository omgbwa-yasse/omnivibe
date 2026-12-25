# Dictionnaire de données — Pharmacie

Généré depuis `models.py`.


## Medicine — medicine

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| product | OneToOneField | oui |  | omni_products.Product | catalogue item  |
| inn | CharField | oui |  |  | international non-proprietary name (INN)  |
| form | CharField | oui |  |  | dosage form  |
| strength | CharField | non |  |  | strength  |
| atc_code | CharField | non |  |  | ATC code  |
| prescription_required | BooleanField | non | False |  | prescription required  |
| controlled | BooleanField | non | False |  | controlled drug (narcotic, psychotropic)  |

## Prescription — prescription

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
| prescriber | CharField | oui |  |  | prescriber  |
| prescribed_on | DateField | oui |  |  | prescribed on  |
| insurer | ForeignKey | non |  | omni_contacts.Contact | insurer  |
| coverage_percent | DecimalField | non | 0 |  | insurer coverage (%)  |
| status | CharField | non | received |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `pharmacy_prescription_number`.

## PrescriptionLine — prescription line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| prescription | ForeignKey | oui |  | omni_pharmacy.Prescription | prescription  |
| medicine | ForeignKey | oui |  | omni_pharmacy.Medicine | medicine  |
| quantity | DecimalField | oui |  |  | quantity prescribed  |
| dispensed | DecimalField | non | 0 |  | quantity dispensed  |
| dosage | CharField | non |  |  | dosage  |

## Dispensation — dispensation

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
| date | DateField | oui |  |  | date  |
| patient | ForeignKey | non |  | omni_contacts.Contact | patient  |
| prescription | ForeignKey | non |  | omni_pharmacy.Prescription | prescription  |
| total | DecimalField | non | 0 |  | total  |
| insurer_share | DecimalField | non | 0 |  | insurer share  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `pharmacy_dispensation_number`.

## DispensationLine — dispensation line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| dispensation | ForeignKey | oui |  | omni_pharmacy.Dispensation | dispensation  |
| medicine | ForeignKey | oui |  | omni_pharmacy.Medicine | medicine  |
| quantity | DecimalField | oui |  |  | quantity  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| lots | JSONField | non |  |  | lots used  |

## ControlledRegister — controlled register

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| date | DateField | oui |  |  | date  |
| medicine | ForeignKey | oui |  | omni_pharmacy.Medicine | medicine  |
| lot | CharField | oui |  |  | lot  |
| quantity | DecimalField | oui |  |  | quantity  |
| patient | ForeignKey | oui |  | omni_contacts.Contact | patient  |
| prescriber | CharField | oui |  |  | prescriber  |
| prescription_number | CharField | oui |  |  | prescription  |
| dispensation_number | CharField | oui |  |  | dispensation  |
