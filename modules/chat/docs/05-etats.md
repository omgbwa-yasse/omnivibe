# États — module chat

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Channel

```mermaid
stateDiagram-v2
  [*] --> active
  active --> archived : archive_channel
  archived --> active : reactivate
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| archive_channel | active | archived | `chat.view_channel` | chat.channel.archived | oui | guard_channel_admin | — |
| reactivate | archived | active | `chat.view_channel` | chat.channel.reactivated | — | guard_channel_admin | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
