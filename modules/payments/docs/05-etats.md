# États — module payments

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Payment

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> confirmed : confirm
  pending --> failed : fail
  pending --> cancelled : cancel
  confirmed --> voided : void
  failed --> [*]
  cancelled --> [*]
  refunded --> [*]
  voided --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| confirm | pending | confirmed | `payments.confirm_payment` | payments.payment.confirmed | — | guard_confirm | effect_confirm |
| fail | pending | failed | `payments.confirm_payment` | payments.payment.failed | oui | — | — |
| cancel | pending | cancelled | `payments.cancel_payment` | payments.payment.cancelled | oui | — | — |
| void | confirmed | voided | `payments.void_payment` | payments.payment.voided | oui | guard_void | effect_void |

États finaux (objet verrouillé, archivable) : failed, cancelled, refunded, voided. Toute autre transition est interdite (409).

## PaymentBatch

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> confirmed : confirm
  draft --> cancelled : cancel
  confirmed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| confirm | draft | confirmed | `payments.confirm_paymentbatch` | payments.batch.confirmed | — | guard_batch_confirm | effect_batch_confirm |
| cancel | draft | cancelled | `payments.change_paymentbatch` | payments.batch.cancelled | oui | — | effect_batch_cancel |

États finaux (objet verrouillé, archivable) : confirmed, cancelled. Toute autre transition est interdite (409).
