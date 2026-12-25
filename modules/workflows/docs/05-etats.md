# États — module workflows

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## WorkflowDefinition

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish
  published --> retired : retire
  retired --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | draft | published | `workflows.manage_definition` | workflows.definition.published | — | guard_publish | effect_publish |
| retire | published | retired | `workflows.manage_definition` | workflows.definition.retired | oui | — | — |

États finaux (objet verrouillé, archivable) : retired. Toute autre transition est interdite (409).

## WorkflowInstance

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> in_progress : submit
  draft --> cancelled : cancel
  in_progress --> cancelled : cancel
  approved --> [*]
  rejected --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| submit | draft | in_progress | `workflows.submit` | workflows.instance.submitted | — | guard_submit | effect_submit |
| cancel | draft, in_progress | cancelled | `workflows.cancel` | workflows.instance.cancelled | oui | guard_cancel | effect_cancel |

États finaux (objet verrouillé, archivable) : approved, rejected, cancelled. Toute autre transition est interdite (409).
