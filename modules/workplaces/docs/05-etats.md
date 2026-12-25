# États — module workplaces

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Workplace

```mermaid
stateDiagram-v2
  [*] --> active
  active --> suspended : suspend
  suspended --> active : reactivate
  archived --> active : reactivate
  active --> archived : archive
  suspended --> archived : archive
  archived --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| suspend | active | suspended | `workplaces.manage_workplace` | workplaces.workplace.suspended | oui | guard_manage | — |
| reactivate | suspended, archived | active | `workplaces.manage_workplace` | workplaces.workplace.reactivated | — | guard_manage | — |
| archive | active, suspended | archived | `workplaces.manage_workplace` | workplaces.workplace.archived | — | guard_manage | — |
| close | archived | closed | `workplaces.manage_workplace` | workplaces.workplace.closed | oui | guard_close | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Invitation

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> accepted : accept
  pending --> declined : decline
  pending --> cancelled : cancel
  accepted --> [*]
  declined --> [*]
  expired --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | pending | accepted | `workplaces.view_workplace` | workplaces.invitation.accepted | — | guard_answer | effect_accept |
| decline | pending | declined | `workplaces.view_workplace` | workplaces.invitation.declined | — | guard_answer | — |
| cancel | pending | cancelled | `workplaces.view_workplace` | — | oui | guard_cancel_invitation | — |

États finaux (objet verrouillé, archivable) : accepted, declined, expired, cancelled. Toute autre transition est interdite (409).

## MembershipRequest

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> approved : approve
  pending --> refused : refuse
  approved --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | pending | approved | `workplaces.view_workplace` | workplaces.request.approved | — | guard_review | effect_approve_request |
| refuse | pending | refused | `workplaces.view_workplace` | workplaces.request.refused | oui | guard_review | — |

États finaux (objet verrouillé, archivable) : approved, refused. Toute autre transition est interdite (409).

## Post

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish
  published --> draft : unpublish
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | draft | published | `workplaces.change_post` | workplaces.post.published | — | guard_publish_post | — |
| unpublish | published | draft | `workplaces.change_post` | — | oui | guard_publish_post | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
