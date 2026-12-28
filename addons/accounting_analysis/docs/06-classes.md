# Dictionnaire de données — Analyse financière

Généré depuis `models.py`.


## BalanceImport — balance import

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | company or file  |
| period_end | DateField | oui |  |  | closing date  |
| currency | CharField | non | XAF |  | devise  |
| notes | TextField | non |  |  | notes  |

## BalanceImportLine — balance import line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| balance | ForeignKey | oui |  | omni_accounting_analysis.BalanceImport | balance  |
| account | CharField | oui |  |  | compte  |
| label | CharField | non |  |  | libellé  |
| debit | DecimalField | non | 0 |  | debit N  |
| credit | DecimalField | non | 0 |  | credit N  |
| previous_debit | DecimalField | non | 0 |  | debit N-1  |
| previous_credit | DecimalField | non | 0 |  | credit N-1  |
