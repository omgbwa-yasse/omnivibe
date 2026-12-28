# États — module church

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Member

```mermaid
stateDiagram-v2
  [*] --> visitor
  visitor --> regular : attend
  visitor --> member : admit
  regular --> member : admit
  inactive --> member : admit
  member --> inactive : deactivate
  regular --> inactive : deactivate
  inactive --> member : reactivate
  member --> transferred : transfer
  regular --> transferred : transfer
  inactive --> transferred : transfer
  visitor --> transferred : transfer
  member --> deceased : decease
  regular --> deceased : decease
  inactive --> deceased : decease
  visitor --> deceased : decease
  transferred --> [*]
  deceased --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| attend | visitor | regular | `church.change_member` | — | — | — | — |
| admit | visitor, regular, inactive | member | `church.admit_member` | church.member.admitted | — | guard_admit | — |
| deactivate | member, regular | inactive | `church.change_member` | — | oui | — | — |
| reactivate | inactive | member | `church.change_member` | — | — | — | — |
| transfer | member, regular, inactive, visitor | transferred | `church.admit_member` | church.member.transferred | oui | — | effect_leave |
| decease | member, regular, inactive, visitor | deceased | `church.admit_member` | church.member.deceased | — | — | effect_leave |

États finaux (objet verrouillé, archivable) : transferred, deceased. Toute autre transition est interdite (409).

## Contribution

```mermaid
stateDiagram-v2
  [*] --> recorded
  recorded --> cancelled : cancel
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| cancel | recorded | cancelled | `church.cancel_contribution` | church.gift.cancelled | oui | — | effect_cancel_gift |

États finaux (objet verrouillé, archivable) : cancelled. Toute autre transition est interdite (409).

## PrayerRequest

```mermaid
stateDiagram-v2
  [*] --> open
  open --> answered : answer
  open --> closed : close
  answered --> [*]
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| answer | open | answered | `church.change_prayerrequest` | — | — | — | — |
| close | open | closed | `church.change_prayerrequest` | — | — | — | — |

États finaux (objet verrouillé, archivable) : answered, closed. Toute autre transition est interdite (409).

## Enrollment

```mermaid
stateDiagram-v2
  [*] --> running
  running --> dropped : drop
  done --> [*]
  dropped --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| drop | running | dropped | `church.change_enrollment` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, dropped. Toute autre transition est interdite (409).

## Appointment

```mermaid
stateDiagram-v2
  [*] --> booked
  booked --> done : hold
  booked --> cancelled : cancel
  booked --> no_show : no_show
  done --> [*]
  cancelled --> [*]
  no_show --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| hold | booked | done | `church.change_appointment` | — | — | — | — |
| cancel | booked | cancelled | `church.change_appointment` | — | — | — | — |
| no_show | booked | no_show | `church.change_appointment` | — | — | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled, no_show. Toute autre transition est interdite (409).

## Campaign

```mermaid
stateDiagram-v2
  [*] --> open
  open --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | open | closed | `church.change_campaign` | church.campaign.closed | — | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Testimony

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> published : publish
  submitted --> rejected : reject
  published --> [*]
  rejected --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | submitted | published | `church.publish_testimony` | church.testimony.published | — | — | — |
| reject | submitted | rejected | `church.publish_testimony` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : published, rejected. Toute autre transition est interdite (409).
