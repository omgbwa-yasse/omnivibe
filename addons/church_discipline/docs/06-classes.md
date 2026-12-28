# Dictionnaire de données — Discipline

Généré depuis `models.py`.


## Measure — measure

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
| needs_end | BooleanField | non | False |  | limited in time  |

Contrainte `uniq_discipline_measure_code`.

## CommitteeMember — committee member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_church.Member | member  |
| role | CharField | non | Membre |  | role  |
| since | DateField | oui |  |  | since  |

Contrainte `discipline_committee_once`.

## Case — case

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
| member | ForeignKey | oui |  | omni_church.Member | person concerned  |
| reported_on | DateField | oui |  |  | reported on  |
| facts | TextField | oui |  |  | facts (confidential)  |
| measure | ForeignKey | non |  | omni_church_discipline.Measure | measure  |
| decision | TextField | non |  |  | decision and reasons  |
| decided_on | DateField | non |  |  | decided on  |
| measure_end | DateField | non |  |  | measure until  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## Recusal — recusal

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| case | ForeignKey | oui |  | omni_church_discipline.Case | case  |
| committee_member | ForeignKey | oui |  | omni_church_discipline.CommitteeMember | committee member  |
| reason | CharField | oui |  |  | motif  |

## Hearing — hearing

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| case | ForeignKey | oui |  | omni_church_discipline.Case | case  |
| date | DateField | oui |  |  | date  |
| person_heard | BooleanField | non | True |  | the person concerned was heard  |
| attendees | CharField | oui |  |  | committee present  |
| notes | TextField | oui |  |  | notes (confidential)  |

## RestorationStep — restoration step

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| case | ForeignKey | oui |  | omni_church_discipline.Case | case  |
| order | PositiveIntegerField | non | 1 |  | order  |
| action | CharField | oui |  |  | step  |
| due_on | DateField | oui |  |  | échéance  |
| done_on | DateField | non |  |  | done on  |
