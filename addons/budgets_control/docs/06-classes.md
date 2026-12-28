# Dictionnaire de données — Contrôle de gestion

Généré depuis `models.py`.


## AlertLevel — alert level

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
| threshold | DecimalField | non | 10 |  | overrun beyond (%)  |
| tone | CharField | non | warn |  | display  |
| notify | BooleanField | non | True |  | notify the budget holders  |

Contrainte `uniq_budgets_control_level_code`.

## VarianceAlert — variance alert

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| line_id_ref | PositiveBigIntegerField | oui |  |  | budget line  |
| line_label | CharField | oui |  |  | line  |
| level | ForeignKey | oui |  | omni_budgets_control.AlertLevel | level  |
| month | DateField | oui |  |  | month  |
| expected | DecimalField | oui |  |  | expected to date  |
| actual | DecimalField | oui |  |  | actual  |
| gap_percent | DecimalField | oui |  |  | gap %  |
| explanation | TextField | non |  |  | explanation / corrective action  |
| status | CharField | non | open |  | statut  |

Contrainte `budgets_control_alert_once`.
