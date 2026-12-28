# Dictionnaire de données — SYCEBNL (entités à but non lucratif)

Généré depuis `models.py`.


## CashCategory — cash category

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
| kind | CharField | oui |  |  | type  |
| account_code | CharField | non |  |  | compte comptable  |

Contrainte `uniq_sycebnl_cash_category_code`.

## Grant — grant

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
| name | CharField | oui |  |  | purpose  |
| donor | ForeignKey | oui |  | omni_contacts.Contact | donor / funder  |
| kind | CharField | non | grant |  | type  |
| amount | DecimalField | non | 0 |  | amount granted  |
| currency | CharField | non | XAF |  | devise  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | until  |
| received | DecimalField | non | 0 |  | received  |
| used | DecimalField | non | 0 |  | used  |
| report_due | DateField | non |  |  | report due  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `uniq_sycebnl_grant_code`.

Contrainte `sycebnl_grant_dates`.

## GrantMovement — grant movement

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| grant | ForeignKey | oui |  | omni_accounting_sycebnl.Grant | grant  |
| kind | CharField | oui |  |  | type  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| label | CharField | oui |  |  | libellé  |
| budget_line | CharField | non |  |  | line of the funder's budget  |
| reference | CharField | non |  |  | pièce justificative  |

Contrainte `sycebnl_movement_positive`.

## CashEntry — cash entry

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
| date | DateField | oui |  |  | date  |
| category | ForeignKey | oui |  | omni_accounting_sycebnl.CashCategory | category  |
| label | CharField | oui |  |  | libellé  |
| amount | DecimalField | non | 0 |  | montant  |
| means | CharField | non | cash |  | means  |
| grant | ForeignKey | non |  | omni_accounting_sycebnl.Grant | grant  |
| reference | CharField | non |  |  | pièce justificative  |

Contrainte `sycebnl_cash_positive`.
