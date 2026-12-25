# États — module marketing

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Campaign

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> to_approve : submit
  to_approve --> approved : approve
  to_approve --> draft : reject
  draft --> scheduled : schedule
  approved --> scheduled : schedule
  scheduled --> draft : unschedule
  draft --> sent : send
  approved --> sent : send
  scheduled --> sent : send
  draft --> cancelled : cancel
  to_approve --> cancelled : cancel
  approved --> cancelled : cancel
  scheduled --> cancelled : cancel
  sent --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| submit | draft | to_approve | `marketing.change_campaign` | marketing.campaign.submitted | — | guard_submit | — |
| approve | to_approve | approved | `marketing.approve_campaign` | marketing.campaign.approved | — | guard_approve | — |
| reject | to_approve | draft | `marketing.approve_campaign` | marketing.campaign.rejected | oui | — | — |
| schedule | draft, approved | scheduled | `marketing.send_campaign` | marketing.campaign.scheduled | — | guard_schedule | — |
| unschedule | scheduled | draft | `marketing.send_campaign` | — | — | — | — |
| send | draft, approved, scheduled | sent | `marketing.send_campaign` | marketing.campaign.sent | — | guard_send | effect_send |
| cancel | draft, to_approve, approved, scheduled | cancelled | `marketing.change_campaign` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : sent, cancelled. Toute autre transition est interdite (409).

## ContentItem

```mermaid
stateDiagram-v2
  [*] --> idea
  idea --> draft : start_draft
  idea --> in_review : submit
  draft --> in_review : submit
  in_review --> approved : approve
  in_review --> draft : reject
  idea --> published : publish
  draft --> published : publish
  approved --> published : publish
  idea --> cancelled : cancel
  draft --> cancelled : cancel
  in_review --> cancelled : cancel
  approved --> cancelled : cancel
  published --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start_draft | idea | draft | `marketing.change_contentitem` | — | — | — | — |
| submit | idea, draft | in_review | `marketing.change_contentitem` | marketing.content.submitted | — | — | — |
| approve | in_review | approved | `marketing.approve_contentitem` | marketing.content.approved | — | guard_content_approve | — |
| reject | in_review | draft | `marketing.approve_contentitem` | — | oui | — | — |
| publish | idea, draft, approved | published | `marketing.publish_contentitem` | marketing.content.published | — | guard_publish | — |
| cancel | idea, draft, in_review, approved | cancelled | `marketing.change_contentitem` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : published, cancelled. Toute autre transition est interdite (409).
