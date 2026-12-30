# Dictionnaire de données — Online association elections

Généré depuis `models.py`.


## OnlineBallot — online ballot

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| election | ForeignKey | oui |  | omni_associations.Election | election  |
| starts_at | DateTimeField | oui |  |  | ouverture  |
| ends_at | DateTimeField | oui |  |  | clôture  |
| secret | BooleanField | non | True |  | vote secret  |
| two_factor | BooleanField | non | True |  | double authentification  |
| electors | PositiveIntegerField | non | 0 |  | membres ayant le droit de vote  |
| turnout | PositiveIntegerField | non | 0 |  | votes exprimés  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `assoc_online_ballot_once`.

## BallotChoice — ballot choice

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| ballot | ForeignKey | oui |  | omni_associations_elections.OnlineBallot | ballot  |
| office | ForeignKey | oui |  | omni_associations.Office | office  |
| candidacy | ForeignKey | non |  | omni_associations.Candidacy | candidacy  |
| votes | PositiveIntegerField | non | 0 |  | voix  |

## BallotVoter — ballot voter

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| ballot | ForeignKey | oui |  | omni_associations_elections.OnlineBallot | ballot  |
| member | ForeignKey | oui |  | omni_associations.Member | adhérent  |
| voted_at | DateTimeField | oui |  |  | a voté le  |
| choices | JSONField | non |  |  | choix  |
| detail | TextField | non |  |  | vote (scrutin public, affiché après la clôture)  |

Contrainte `assoc_ballot_voter_once`.
