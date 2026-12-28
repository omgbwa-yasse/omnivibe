# Dictionnaire de données — Évangélisation

Généré depuis `models.py`.


## Campaign — campaign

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
| name | CharField | oui |  |  | nom  |
| start | DateField | oui |  |  | de  |
| end | DateField | oui |  |  | until  |
| goal_contacts | PositiveIntegerField | non | 0 |  | goal: people met  |
| theme | CharField | non |  |  | theme  |
| status | CharField | non | planned |  | statut  |

Contrainte `uniq_evangelism_campaign_code`.

## Zone — zone

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| campaign | ForeignKey | oui |  | omni_church_evangelism.Campaign | campaign  |
| name | CharField | oui |  |  | zone  |
| area | CharField | non |  |  | neighbourhoods / landmarks  |

## Team — team

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| campaign | ForeignKey | oui |  | omni_church_evangelism.Campaign | campaign  |
| name | CharField | oui |  |  | team  |
| leader | ForeignKey | oui |  | omni_church.Member | leader  |

## TeamMember — team member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| team | ForeignKey | oui |  | omni_church_evangelism.Team | team  |
| member | ForeignKey | oui |  | omni_church.Member | member  |

Contrainte `evangelism_team_member_once`.

## Outing — outing

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| team | ForeignKey | oui |  | omni_church_evangelism.Team | team  |
| zone | ForeignKey | oui |  | omni_church_evangelism.Zone | zone  |
| date | DateField | oui |  |  | date  |
| hours | DecimalField | non | 2 |  | hours  |
| tracts | PositiveIntegerField | non | 0 |  | tracts / bibles given  |
| report | TextField | non |  |  | report  |
| status | CharField | non | planned |  | statut  |

## FieldContact — field contact

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| outing | ForeignKey | oui |  | omni_church_evangelism.Outing | outing  |
| name | CharField | oui |  |  | nom  |
| phone | CharField | non |  |  | téléphone  |
| area | CharField | non |  |  | neighbourhood  |
| interest | CharField | non | none |  | interest  |
| consent | BooleanField | non | False |  | agrees to be contacted  |
| notes | TextField | non |  |  | notes  |
| member_ref | CharField | non |  |  | visitor record  |
| status | CharField | non | new |  | statut  |
