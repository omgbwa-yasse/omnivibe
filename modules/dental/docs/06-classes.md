# Dictionnaire de données — Cabinet dentaire

Généré depuis `models.py`.


## DentalPatient — dental patient

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | person  |
| birth_date | DateField | non |  |  | birth date  |
| medical_alerts | TextField | non |  |  | medical alerts (allergies, anticoagulants…)  |
| recall_months | PositiveSmallIntegerField | non | 0 |  | check-up every (months)  |
| last_visit | DateField | non |  |  | last visit  |
| next_recall | DateField | non |  |  | next check-up  |

## ToothRecord — tooth record

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| patient | ForeignKey | oui |  | omni_dental.DentalPatient | patient  |
| tooth | PositiveSmallIntegerField | oui |  |  | tooth (FDI)  |
| state | CharField | non | healthy |  | state  |
| note | CharField | non |  |  | note  |

Contrainte `dental_tooth_once`.

## TreatmentPlan — treatment plan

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
| patient | ForeignKey | oui |  | omni_dental.DentalPatient | patient  |
| date | DateField | oui |  |  | date  |
| total | DecimalField | non | 0 |  | total  |
| accepted_at | DateTimeField | non |  |  | accepted at  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `dental_plan_number`.

## TreatmentItem — treatment item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| plan | ForeignKey | oui |  | omni_dental.TreatmentPlan | plan  |
| tooth | PositiveSmallIntegerField | non |  |  | tooth (FDI)  |
| surface | CharField | non |  |  | surface  |
| procedure | CharField | oui |  |  | procedure  |
| result_state | CharField | non |  |  | tooth state after care  |
| price | DecimalField | non | 0 |  | price  |
| done_on | DateField | non |  |  | done on  |
