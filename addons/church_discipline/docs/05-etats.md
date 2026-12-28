# États — module church_discipline

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Case

```mermaid
stateDiagram-v2
  [*] --> open
  open --> hearing : hear
  hearing --> decided : decide
  appealed --> decided : decide
  decided --> appealed : appeal
  decided --> restoring : restore
  open --> closed : close
  decided --> closed : close
  restoring --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| hear | open | hearing | `church_discipline.handle_case` | — | — | — | — |
| decide | hearing, appealed | decided | `church_discipline.decide_case` | church_discipline.case.decided | — | guard_decide | — |
| appeal | decided | appealed | `church_discipline.handle_case` | — | oui | guard_appeal | — |
| restore | decided | restoring | `church_discipline.handle_case` | — | — | — | — |
| close | open, decided, restoring | closed | `church_discipline.decide_case` | — | oui | guard_close | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).
