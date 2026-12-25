# 05 — États

## Livraison
```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> planned: add_deliveries
  planned --> pending: remove_delivery
  planned --> out: start_round
  out --> delivered: deliver
  out --> failed: fail
  failed --> pending: reschedule (RG12)
  pending --> cancelled: cancel
  planned --> cancelled: cancel
  delivered --> [*]
  cancelled --> [*]
```
Interdits : livrer une livraison non « en route » ; annuler une livraison en route ou livrée ; modifier hors pending/planned.

## Tournée
```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> in_progress: start_round (RG09)
  planned --> cancelled: cancel_round (livraisons → pending)
  in_progress --> completed: complete_round (RG09)
```
| De | Vers | Permission |
|----|------|-----------|
| planned | in_progress | `fleet.drive` (son chauffeur) ou `fleet.dispatch` |
| in_progress | completed | idem |
| planned | cancelled | `fleet.dispatch` |

## Véhicule
available ⇄ unavailable (`fleet.manage`, motif) ; available/unavailable → retired (RG13). Un véhicule indisponible ou réformé ne peut pas être affecté à une tournée.

## Sinistre
open → closed (`fleet.manage`).
