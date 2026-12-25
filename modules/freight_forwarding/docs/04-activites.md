# 65 Transit / logistique — Activités (v0.2)

```mermaid
flowchart TD
  subgraph Commercial
    A01[Cotation] --> D1{Acceptée avant échéance ? ⚙ P06}
    D1 -- Oui --> A02[Dossier ouvert, estimations]
    D1 -- Non --> A01b[Refusée ou expirée]
  end
  subgraph Opérations
    A02 --> A03[Documents attendus selon le régime]
    A03 --> D2{Tous reçus ?}
    D2 -- Non --> A03
    D2 -- Oui --> A04[Déclarer]
  end
  subgraph Déclarant
    A04 --> A05[Déposer, liquider]
    A05 --> D3{⚙ P07 provision suffisante ?}
    D3 -- Non --> A05b[Demander une provision]
    D3 -- Oui --> A06[Payer les droits ⚡ duties.paid]
  end
  subgraph Opérations
    A06 --> A07[Bon à enlever ⚡ shipment.released]
    A07 --> A08[Transport de livraison, preuve de livraison ⚡ haulage.delivered]
    A08 --> A09[Restitution du vide]
    A09 --> A10[Clôture : franchises, facture ⚡ shipment.closed]
  end
  T1((Tâche quotidienne)) --> A11[Alerte fin de franchise ⚡ container.free_time_ending ⚙ P08]
```

| Code | Activité | Service | Règles |
|---|---|---|---|
| A01 | Coter | `guard_send_quote` | RG09, RG10 |
| A02 | Accepter la cotation | `effect_accept_quote` | RG10 |
| A03 | Recevoir les documents | `guard_documents`, `validate_document` | RG07 |
| A04 | Déclarer | `guard_declare` | RG07 |
| A05 | Déposer, liquider | `guard_lodge`, `assess` | RG02 |
| A06 | Payer les droits | `guard_pay`, `effect_pay` | RG03, RG13 |
| A07 | Bon à enlever | `guard_release` | RG03 |
| A08 | Livrer | `effect_depart_haulage`, `guard_deliver_haulage` | RG15 |
| A10 | Clôturer | `guard_close` | RG04, RG05, RG11, RG12, RG14 |
| A11 | Alerter | `daily`, `free_time_alerts` | RG17 |
