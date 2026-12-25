# Dictionnaire de données — Hôpital / clinique

Généré depuis `models.py`.


## Patient — patient

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | medical record number  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | person  |
| birth_date | DateField | oui |  |  | birth date  |
| sex | CharField | oui |  |  | sex  |
| blood_group | CharField | non |  |  | blood group  |
| allergies | TextField | non |  |  | known allergies  |
| emergency_contact | CharField | non |  |  | emergency contact  |
| insurer | ForeignKey | non |  | omni_contacts.Contact | insurer  |
| policy_number | CharField | non |  |  | policy number  |
| coverage_percent | DecimalField | non | 0 |  | insurer coverage (%)  |

Contrainte `hospital_patient_number`.

Contrainte `hospital_coverage_range`.

## Ward — ward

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
| kind | CharField | non | ward |  | type  |
| day_rate | DecimalField | non | 0 |  | daily bed rate  |

Contrainte `hospital_ward_code`.

## Bed — bed

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| ward | ForeignKey | oui |  | omni_hospital.Ward | ward  |
| code | CharField | oui |  |  | bed  |
| status | CharField | non | available |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `hospital_bed_code`.

## Encounter — encounter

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
| patient | ForeignKey | oui |  | omni_hospital.Patient | patient  |
| date | DateField | oui |  |  | date  |
| kind | CharField | non | outpatient |  | type  |
| practitioner | ForeignKey | non |  | auth.User | practitioner  |
| reason | TextField | oui |  |  | reason for visit  |
| temperature | DecimalField | non |  |  | temperature (°C)  |
| blood_pressure | CharField | non |  |  | blood pressure  |
| pulse | PositiveSmallIntegerField | non |  |  | pulse (bpm)  |
| weight | DecimalField | non |  |  | weight (kg)  |
| examination | TextField | non |  |  | clinical examination  |
| diagnosis | TextField | non |  |  | diagnosis  |
| icd10 | CharField | non |  |  | ICD-10 code  |
| total | DecimalField | non | 0 |  | total  |
| insurer_share | DecimalField | non | 0 |  | insurer share  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| closed_at | DateTimeField | non |  |  | closed at  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `hospital_encounter_number`.

## Admission — admission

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
| patient | ForeignKey | oui |  | omni_hospital.Patient | patient  |
| bed | ForeignKey | oui |  | omni_hospital.Bed | bed  |
| admitted_on | DateField | oui |  |  | admitted on  |
| reason | TextField | oui |  |  | reason for admission  |
| practitioner | ForeignKey | non |  | auth.User | attending practitioner  |
| discharged_on | DateField | non |  |  | discharged on  |
| discharge_summary | TextField | non |  |  | discharge summary  |
| total | DecimalField | non | 0 |  | total  |
| insurer_share | DecimalField | non | 0 |  | insurer share  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | admitted |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `hospital_admission_number`.

Contrainte `hospital_one_open_admission`.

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
| encounter | ForeignKey | oui |  | omni_hospital.Encounter | encounter  |
| drug | CharField | oui |  |  | medicine  |
| dosage | CharField | oui |  |  | dosage  |
| duration_days | PositiveSmallIntegerField | non | 1 |  | duration (days)  |
| instructions | CharField | non |  |  | instructions  |
| allergy_override | BooleanField | non | False |  | allergy risk accepted by the practitioner  |

## MedicalAct — medical act

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| encounter | ForeignKey | non |  | omni_hospital.Encounter | encounter  |
| admission | ForeignKey | non |  | omni_hospital.Admission | admission  |
| kind | CharField | oui |  |  | type  |
| product | ForeignKey | non |  | omni_products.Product | catalogue item  |
| description | CharField | oui |  |  | description  |
| date | DateField | oui |  |  | date  |
| quantity | DecimalField | non | 1 |  | quantity  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| performed_by | ForeignKey | non |  | auth.User | performed by  |

Contrainte `hospital_act_one_parent`.
