# 93 Coursier — Activités (v0.2)

```mermaid
flowchart TD
  subgraph Client ou marchand
    A01[Commande : enlèvement, arrêts, livraison, espèces] --> A02[Prix ⚙ P02–P04, P09, P11, P12]
  end
  subgraph Répartiteur
    A02 --> D1{Tournée planifiée ?}
    D1 -- Oui --> A03[Tournée : ordre de passage, démarrage ⚡ route.started]
    D1 -- Non --> A04[Affectation au plus proche ⚙ P05 P06 P13 ⚡ order.assigned]
  end
  subgraph Livreur
    A03 --> A05[Enlèvement ⚡ order.picked_up]
    A04 --> A05
    A05 --> A06[Arrêts]
    A06 --> D2{Remise possible ?}
    D2 -- Oui --> A07[Code ⚙ P07, réceptionnaire, espèces → 28 ⚡ order.delivered]
    D2 -- Non --> A08[Incident, échec ⚙ P08 ⚡ order.failed]
    A07 --> A09[Remise des espèces ⚙ P14 ⚡ cash.remitted]
  end
  subgraph Gestion
    A09 --> A10[Reversement au marchand ⚙ P16]
    A11[Rémunération des livreurs ⚙ P15]
  end
  T1((Tâche quotidienne)) --> A12[Effacement ⚙ P17, documents, plafonds ⚡ cash.over_limit]
```

| Code | Activité | Service |
|---|---|---|
| A02 | Prix | `price_order`, `quote` |
| A03 | Tournée | `sequence_route`, `guard_start_route` |
| A04 | Affectation | `guard_assign`, `can_take` |
| A06 | Arrêts | `complete_stop` |
| A07 | Livraison | `guard_deliver` |
| A08 | Échec | `guard_fail` |
| A09 | Remise | `remit` |
| A10, A11 | Reversements | `validate_merchant_payout`, `validate_courier_payout` |
| A12 | Tâche quotidienne | `daily`, `anonymize` |
