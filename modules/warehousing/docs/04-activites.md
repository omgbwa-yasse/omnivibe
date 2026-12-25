# 92 Entrepôt pour tiers — Activités (v0.2)

```mermaid
flowchart TD
  subgraph Client
    A01[Avis d'arrivée] --> A02
  end
  subgraph Quai
    A02[Arrivée du camion] --> A03[Réception : quantités, lots, péremptions, avaries]
    A03 --> D1{Écart > ⚙ P06 ou avarie ?}
    D1 -- Oui --> A04[Écart + quarantaine ⚡ discrepancy.notified]
    D1 -- Non --> A05
    A04 --> A05[Rangement guidé]
  end
  subgraph Préparation
    A06[Commande du client] --> A07[Vague ou réservation FEFO]
    A07 --> A08[Prélèvement par emplacement]
    A08 --> A09[Colis SSCC ⚙ P07]
    A09 --> A10[Expédition ⚡ order.shipped]
  end
  subgraph Gestion
    A11[Inventaire tournant ⚙ P08] --> A12[Validation, ajustements ⚙ P09]
    A13[Fin de période] --> A14[Relevé et facture]
  end
  T1((Tâche quotidienne)) --> A15[Alertes de péremption ⚡ stock.expiring ⚙ P11]
```

| Code | Activité | Service |
|---|---|---|
| A02 | Arrivée | `guard_arrive` |
| A03–A04 | Réception, écarts | `guard_receive` |
| A05 | Rangement | `suggest_location`, `guard_putaway` |
| A07 | Réservation | `allocate`, `guard_release_wave` |
| A08 | Prélèvement | `pick_task`, `guard_pick` |
| A09 | Colis | `validate_parcel`, `label_parcel` |
| A10 | Expédition | `guard_ship` |
| A12 | Validation d'inventaire | `guard_validate_count` |
| A14 | Facturation | `bill_period` |
| A15 | Alertes | `daily` |
