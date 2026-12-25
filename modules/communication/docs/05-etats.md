# États — module communication

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Conversation

```mermaid
stateDiagram-v2
  [*] --> open
  open --> resolved : resolve
  pending --> resolved : resolve
  resolved --> open : reopen
  open --> closed : close
  pending --> closed : close
  resolved --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| resolve | open, pending | resolved | `communication.change_conversation` | communication.conversation.resolved | — | guard_resolve | effect_resolve |
| reopen | resolved | open | `communication.change_conversation` | — | — | — | effect_reopen |
| close | open, pending, resolved | closed | `communication.close_conversation` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## PressRelease

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> in_review : submit
  in_review --> approved : approve
  in_review --> draft : reject
  draft --> published : publish
  approved --> published : publish
  draft --> cancelled : cancel
  in_review --> cancelled : cancel
  approved --> cancelled : cancel
  published --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| submit | draft | in_review | `communication.change_pressrelease` | — | — | — | — |
| approve | in_review | approved | `communication.approve_pressrelease` | communication.press.approved | — | guard_press_approve | — |
| reject | in_review | draft | `communication.approve_pressrelease` | — | oui | — | — |
| publish | draft, approved | published | `communication.publish_pressrelease` | communication.press.published | — | guard_publish | effect_publish |
| cancel | draft, in_review, approved | cancelled | `communication.change_pressrelease` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : published, cancelled. Toute autre transition est interdite (409).

## Announcement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish
  published --> draft : withdraw
  draft --> archived : file
  published --> archived : file
  archived --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | draft | published | `communication.publish_announcement` | communication.announcement.published | — | guard_announce | effect_announce |
| withdraw | published | draft | `communication.publish_announcement` | — | oui | — | — |
| file | draft, published | archived | `communication.publish_announcement` | — | — | — | — |

États finaux (objet verrouillé, archivable) : archived. Toute autre transition est interdite (409).

## CommunicationPlan

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  active --> closed : close
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft | active | `communication.change_communicationplan` | — | — | — | — |
| close | active | closed | `communication.change_communicationplan` | — | — | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
