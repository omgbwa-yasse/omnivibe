# Dictionnaire de données — Maison de retraite

Généré depuis `models.py`.


## Room — room

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | CharField | oui |  |  | room  |
| capacity | PositiveSmallIntegerField | non | 1 |  | beds  |
| monthly_rate | DecimalField | non | 0 |  | monthly accommodation rate  |

Contrainte `nh_room_code`.

## Resident — resident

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
| payer | ForeignKey | oui |  | omni_contacts.Contact | payer (family, guardian)  |
| room | ForeignKey | oui |  | omni_nursing_home.Room | room  |
| birth_date | DateField | oui |  |  | birth date  |
| admitted_on | DateField | oui |  |  | admitted on  |
| dependency | PositiveSmallIntegerField | non | 6 |  | dependency level (GIR 1 = highest, 6 = autonomous)  |
| care_fee | DecimalField | non | 0 |  | monthly care fee  |
| diet | CharField | non |  |  | diet  |
| allergies | TextField | non |  |  | known allergies  |
| emergency_contact | CharField | non |  |  | emergency contact  |
| left_on | DateField | non |  |  | left on  |
| status | CharField | non | active |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `nh_gir_range`.

## CarePlanItem — care plan item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| resident | ForeignKey | oui |  | omni_nursing_home.Resident | resident  |
| need | CharField | oui |  |  | need  |
| action | TextField | oui |  |  | planned care  |
| frequency | CharField | oui |  |  | frequency  |
| review_on | DateField | non |  |  | review on  |
| is_active | BooleanField | non | True |  | actif  |

## MedicationOrder — medication order

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| resident | ForeignKey | oui |  | omni_nursing_home.Resident | resident  |
| medicine | CharField | oui |  |  | medicine  |
| dose | CharField | oui |  |  | dose  |
| times | CharField | oui |  |  | times (e.g. 08:00,20:00)  |
| start_on | DateField | oui |  |  | from  |
| end_on | DateField | non |  |  | until  |
| prescriber | CharField | non |  |  | prescriber  |

## Administration — administration

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| order | ForeignKey | oui |  | omni_nursing_home.MedicationOrder | order  |
| planned_at | DateTimeField | oui |  |  | planned at  |
| outcome | CharField | oui |  |  | outcome  |
| note | CharField | non |  |  | note  |

Contrainte `nh_dose_once`.

## MonthlyBill — monthly bill

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| resident | ForeignKey | oui |  | omni_nursing_home.Resident | resident  |
| month | DateField | oui |  |  | month  |
| amount | DecimalField | non | 0 |  | amount  |
| invoice | ForeignKey | non |  | omni_sales.SalesDocument | invoice  |

Contrainte `nh_bill_once`.
