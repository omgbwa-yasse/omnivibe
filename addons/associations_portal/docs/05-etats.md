# États — module associations_portal

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## DuesPledge

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> accepted : accept
  pending --> declined : decline
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | pending | accepted | `associations_portal.change_duespledge` | — | — | guard_accept_pledge | — |
| decline | pending | declined | `associations_portal.change_duespledge` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
