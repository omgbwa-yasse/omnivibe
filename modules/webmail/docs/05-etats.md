# États — module webmail

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## EmailAccount

```mermaid
stateDiagram-v2
  [*] --> active
  active --> paused : pause
  error --> paused : pause
  paused --> active : resume
  error --> active : resume
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| pause | active, error | paused | `webmail.view_emailaccount` | webmail.account.paused | oui | guard_account | — |
| resume | paused, error | active | `webmail.view_emailaccount` | webmail.account.resumed | — | guard_account | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
