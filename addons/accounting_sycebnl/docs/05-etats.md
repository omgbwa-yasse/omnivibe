# États — module accounting_sycebnl

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Grant

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  active --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft | active | `accounting_sycebnl.manage_grant` | accounting_sycebnl.grant.activated | — | — | — |
| close | active | closed | `accounting_sycebnl.manage_grant` | accounting_sycebnl.grant.closed | — | guard_close | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).
