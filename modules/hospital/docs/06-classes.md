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
| number | CharField | non |  |  | numéro  |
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
| number | CharField | non |  |  | numéro  |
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
| quantity | DecimalField | non | 1 |  | quantité  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| performed_by | ForeignKey | non |  | auth.User | performed by  |

Contrainte `hospital_act_one_parent`.

## Pregnancy — pregnancy

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| patient | ForeignKey | oui |  | omni_hospital.Patient | patient  |
| last_period | DateField | oui |  |  | first day of last period (LMP)  |
| due_date | DateField | non |  |  | expected delivery date  |
| gravida | PositiveSmallIntegerField | non | 1 |  | gravidity (G)  |
| para | PositiveSmallIntegerField | non | 0 |  | parity (P)  |
| risk | CharField | non | low |  | risk  |
| risk_factors | TextField | non |  |  | risk factors  |
| midwife | ForeignKey | non |  | auth.User | midwife / follow-up  |
| status | CharField | non | ongoing |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## AntenatalVisit — antenatal visit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| pregnancy | ForeignKey | oui |  | omni_hospital.Pregnancy | pregnancy  |
| rank | PositiveSmallIntegerField | non | 1 |  | visit number (ANC)  |
| date | DateField | oui |  |  | date  |
| weeks | DecimalField | non | 0 |  | gestational age (weeks)  |
| weight | DecimalField | non |  |  | weight (kg)  |
| blood_pressure | CharField | non |  |  | blood pressure  |
| fundal_height | DecimalField | non |  |  | fundal height (cm)  |
| fetal_heart_rate | PositiveSmallIntegerField | non |  |  | fetal heart rate  |
| notes | TextField | non |  |  | notes  |
| next_visit | DateField | non |  |  | next visit  |

## Delivery — delivery

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| pregnancy | OneToOneField | oui |  | omni_hospital.Pregnancy | pregnancy  |
| date | DateTimeField | oui |  |  | date and time  |
| mode | CharField | non | vaginal |  | mode  |
| weeks | DecimalField | non | 0 |  | term (weeks)  |
| blood_loss_ml | PositiveIntegerField | non |  |  | blood loss (ml)  |
| complications | TextField | non |  |  | complications  |
| practitioner | ForeignKey | non |  | auth.User | delivered by  |

## Newborn — newborn

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| delivery | ForeignKey | oui |  | omni_hospital.Delivery | delivery  |
| sex | CharField | oui |  |  | sex  |
| weight_g | PositiveIntegerField | oui |  |  | birth weight (g)  |
| apgar_1 | PositiveSmallIntegerField | non |  |  | Apgar at 1 min  |
| apgar_5 | PositiveSmallIntegerField | non |  |  | Apgar at 5 min  |
| alive | BooleanField | non | True |  | born alive  |
| patient | ForeignKey | non |  | omni_hospital.Patient | record of the child  |

Contrainte `hospital_apgar_range`.

## Vaccine — vaccine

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
| disease | CharField | non |  |  | diseases prevented  |

Contrainte `hospital_vaccine_code`.

## ScheduleDose — schedule dose

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| vaccine | ForeignKey | oui |  | omni_hospital.Vaccine | vaccine  |
| dose_number | PositiveSmallIntegerField | non | 1 |  | dose  |
| age_days | PositiveIntegerField | non | 0 |  | recommended age (days)  |
| label | CharField | non |  |  | libellé  |

Contrainte `hospital_schedule_dose`.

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
| patient | ForeignKey | oui |  | omni_hospital.Patient | patient  |
| vaccine | ForeignKey | oui |  | omni_hospital.Vaccine | vaccine  |
| dose_number | PositiveSmallIntegerField | non | 1 |  | dose  |
| date | DateField | oui |  |  | date given  |
| lot_number | CharField | non |  |  | vaccine lot  |
| site | CharField | non |  |  | injection site  |
| next_due | DateField | non |  |  | next dose due  |
| given_by | ForeignKey | non |  | auth.User | given by  |
| adverse_event | TextField | non |  |  | adverse event after immunisation  |

Contrainte `hospital_vaccination_dose`.

## ImagingModality — imaging modality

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
| price | DecimalField | non | 0 |  | default price  |

Contrainte `hospital_modality_code`.

## ImagingRequest — imaging request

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
| patient | ForeignKey | oui |  | omni_hospital.Patient | patient  |
| encounter | ForeignKey | non |  | omni_hospital.Encounter | consultation (billing)  |
| modality | ForeignKey | oui |  | omni_hospital.ImagingModality | modality  |
| exam | CharField | oui |  |  | examination  |
| clinical_info | TextField | non |  |  | clinical information  |
| urgent | BooleanField | non | False |  | urgent  |
| scheduled_at | DateTimeField | non |  |  | appointment  |
| performed_at | DateTimeField | non |  |  | performed at  |
| images_url | CharField | non |  |  | images (PACS link)  |
| report | TextField | non |  |  | report  |
| conclusion | TextField | non |  |  | conclusion  |
| radiologist | ForeignKey | non |  | auth.User | radiologist  |
| reported_at | DateTimeField | non |  |  | reported at  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## OperatingRoom — operating room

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

Contrainte `hospital_room_code`.

## Surgery — surgery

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
| patient | ForeignKey | oui |  | omni_hospital.Patient | patient  |
| admission | ForeignKey | non |  | omni_hospital.Admission | admission  |
| room | ForeignKey | oui |  | omni_hospital.OperatingRoom | room  |
| procedure | CharField | oui |  |  | procedure  |
| planned_at | DateTimeField | oui |  |  | planned at  |
| planned_minutes | PositiveIntegerField | non | 60 |  | planned duration (min)  |
| surgeon | ForeignKey | non |  | auth.User | surgeon  |
| anaesthetist | ForeignKey | non |  | auth.User | anaesthetist  |
| team | CharField | non |  |  | other team members  |
| anaesthesia | CharField | non |  |  | anaesthesia  |
| asa_score | PositiveSmallIntegerField | non |  |  | ASA score  |
| sign_in | BooleanField | non | False |  | WHO checklist: sign in (before induction)  |
| time_out | BooleanField | non | False |  | WHO checklist: time out (before incision)  |
| sign_out | BooleanField | non | False |  | WHO checklist: sign out (before leaving)  |
| started_at | DateTimeField | non |  |  | started at  |
| ended_at | DateTimeField | non |  |  | ended at  |
| operative_report | TextField | non |  |  | operative report  |
| complications | TextField | non |  |  | complications  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `hospital_asa_range`.
