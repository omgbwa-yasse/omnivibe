# Dictionnaire de données — Audit analytique des écritures

Généré depuis `models.py`.


## AnalyticTest — analytic test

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
| kind | CharField | oui |  |  | test  |
| threshold | DecimalField | non | 0 |  | amount threshold  |
| days | PositiveIntegerField | non | 7 |  | window (days)  |
| count | PositiveIntegerField | non | 2 |  | count — Number of payments, or uses of an account |
| severity | CharField | non | medium |  | severity  |

Contrainte `uniq_ia_analytic_test_code`.

## AnalyticRun — analytic run

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | until  |
| entries | PositiveIntegerField | non | 0 |  | entries analysed  |
| anomalies | PositiveIntegerField | non | 0 |  | anomalies  |
| ran_at | DateTimeField | non |  |  | run at  |
| summary | JSONField | non |  |  | result per test  |

## Anomaly — anomaly

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| run | ForeignKey | oui |  | omni_internal_audit_analytics.AnalyticRun | run  |
| test | ForeignKey | oui |  | omni_internal_audit_analytics.AnalyticTest | test  |
| entry_number | CharField | non |  |  | entrée  |
| date | DateField | non |  |  | date  |
| account | CharField | non |  |  | compte  |
| partner | CharField | non |  |  | tiers  |
| amount | DecimalField | non | 0 |  | montant  |
| description | TextField | oui |  |  | why it is flagged  |
| justification | TextField | non |  |  | justification  |
| finding_ref | CharField | non |  |  | finding  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | motif  |
