# États — module freight_forwarding

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Shipment

```mermaid
stateDiagram-v2
  [*] --> opened
  opened --> documents : documents
  documents --> declared : declare
  declared --> released : release
  released --> delivered : deliver
  delivered --> closed : close
  opened --> cancelled : cancel
  documents --> cancelled : cancel
  closed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| documents | opened | documents | `freight_forwarding.change_shipment` | — | — | guard_documents | effect |
| declare | documents | declared | `freight_forwarding.change_shipment` | freight_forwarding.shipment.declared | — | guard_declare | effect |
| release | declared | released | `freight_forwarding.release_shipment` | freight_forwarding.shipment.released | — | guard_release | effect |
| deliver | released | delivered | `freight_forwarding.change_shipment` | freight_forwarding.shipment.delivered | — | — | effect |
| close | delivered | closed | `freight_forwarding.invoice_shipment` | freight_forwarding.shipment.closed | — | guard_close | — |
| cancel | opened, documents | cancelled | `freight_forwarding.change_shipment` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed, cancelled. Toute autre transition est interdite (409).

## Quotation

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent : send
  sent --> accepted : accept
  sent --> refused : refuse
  accepted --> [*]
  refused --> [*]
  expired --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | draft | sent | `freight_forwarding.change_quotation` | freight_forwarding.quotation.sent | — | guard_send_quote | — |
| accept | sent | accepted | `freight_forwarding.change_quotation` | freight_forwarding.quotation.accepted | — | guard_accept_quote | effect_accept_quote |
| refuse | sent | refused | `freight_forwarding.change_quotation` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : accepted, refused, expired. Toute autre transition est interdite (409).

## Haulage

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> on_road : depart
  on_road --> delivered : deliver
  planned --> cancelled : cancel
  delivered --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| depart | planned | on_road | `freight_forwarding.change_haulage` | — | — | — | effect_depart_haulage |
| deliver | on_road | delivered | `freight_forwarding.change_haulage` | freight_forwarding.haulage.delivered | — | guard_deliver_haulage | effect_deliver_haulage |
| cancel | planned | cancelled | `freight_forwarding.change_haulage` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : delivered, cancelled. Toute autre transition est interdite (409).

## CargoClaim

```mermaid
stateDiagram-v2
  [*] --> open
  open --> filed : file
  filed --> settled : settle
  open --> rejected : reject
  filed --> rejected : reject
  settled --> [*]
  rejected --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| file | open | filed | `freight_forwarding.manage_claim` | freight_forwarding.claim.filed | — | guard_file_claim | — |
| settle | filed | settled | `freight_forwarding.manage_claim` | — | — | guard_settle_claim | — |
| reject | open, filed | rejected | `freight_forwarding.manage_claim` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : settled, rejected. Toute autre transition est interdite (409).

## Declaration

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> lodged : lodge
  lodged --> assessed : assess
  assessed --> paid : pay
  paid --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| lodge | draft | lodged | `freight_forwarding.change_declaration` | — | — | guard_lodge | — |
| assess | lodged | assessed | `freight_forwarding.change_declaration` | — | — | — | — |
| pay | assessed | paid | `freight_forwarding.pay_declaration` | freight_forwarding.duties.paid | — | guard_pay | effect_pay |

États finaux (objet verrouillé, archivable) : paid. Toute autre transition est interdite (409).

## Subcontract

```mermaid
stateDiagram-v2
  [*] --> ordered
  ordered --> done : done
  ordered --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| done | ordered | done | `freight_forwarding.change_subcontract` | — | — | guard_done_subcontract | effect_done_subcontract |
| cancel | ordered | cancelled | `freight_forwarding.change_subcontract` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).
