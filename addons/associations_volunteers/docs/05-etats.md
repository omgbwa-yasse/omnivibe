# États — module associations_volunteers

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## MissionApplication

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> accepted : accept
  declined --> accepted : accept
  pending --> declined : decline
  accepted --> declined : decline
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | pending, declined | accepted | `associations_volunteers.change_missionapplication` | — | — | guard_accept | — |
| decline | pending, accepted | declined | `associations_volunteers.change_missionapplication` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
