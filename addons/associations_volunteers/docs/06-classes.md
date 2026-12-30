# Dictionnaire de données — Association volunteers

Généré depuis `models.py`.


## Volunteer — volunteer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| skills | JSONField | non |  |  | skills  |
| availability | CharField | non |  |  | availability  |
| active | BooleanField | non | True |  | actif  |

## VolunteerMission — volunteer mission

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| title | CharField | oui |  |  | titre  |
| place | CharField | non |  |  | place  |
| starts_on | DateField | oui |  |  | début  |
| ends_on | DateField | non |  |  | fin  |
| seats | PositiveIntegerField | non | 0 |  | seats  |
| status | CharField | non | open |  | statut  |

## MissionApplication — mission application

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| mission | ForeignKey | oui |  | omni_associations_volunteers.VolunteerMission | mission  |
| member | ForeignKey | oui |  | omni_associations.Member | adhérent  |
| status | CharField | non | pending |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `assoc_mission_application_once`.
