# 48 Gestion locative — Activités (v0.2)

```mermaid
flowchart TD
  subgraph Gestionnaire
    A01[Mandat signé ⚙ P14] --> A02[Biens rattachés au mandat]
    A02 --> A03[Bail brouillon ⚙ P04]
    A03 --> A04[État des lieux d'entrée signé ⚙ P05]
    A04 --> D1{Garantie ? ⚙ P08}
    D1 -- manque --> A03
    D1 -- ok --> A05[Activer ⚡ lease.activated]
  end
  subgraph Tâche quotidienne
    A05 --> A06[Appel du 1er du mois ⚡ rent_call.issued]
    A06 --> D2{Payé à l'échéance ?}
    D2 -- non --> A07[Relance du niveau atteint ⚡ reminder.sent]
  end
  subgraph Comptable
    D2 -- oui --> A08[Encaissement et lettrage ⚡ payment.received]
    A07 --> A08
    A08 --> A09[Quittance]
    A09 --> A10[Relevé de gérance mensuel ⚙ P16]
    A10 --> A11[Reversement au propriétaire ⚡ statement.paid]
  end
  subgraph Fin du bail
    A05 --> A12[Préavis ⚡ lease.notice_given]
    A12 --> A13[État des lieux de sortie copié de l'entrée]
    A13 --> A14[Comparaison et retenues motivées ⚙ P12]
    A14 --> A15[Fin ⚡ lease.ended]
    A15 --> A16[Restitution du dépôt ⚙ P11 ⚡ deposit.refunded]
  end
```

```mermaid
flowchart TD
  B01[Dépenses de l'année] --> D3{Récupérable ?}
  D3 -- non --> B02[Relevé du propriétaire]
  D3 -- oui --> B03[Part du lot ⚙ P13 × jours loués]
  B03 --> B04[− provisions appelées]
  B04 --> D4{Solde}
  D4 -- positif --> B05[Appel de régularisation]
  D4 -- négatif --> B06[Avoir lettré sur les appels suivants]
```

| Code | Activité | Service | Règles |
|---|---|---|---|
| A01 | Créer un mandat | `validate_mandate` | RG12 |
| A03 | Créer un bail | `validate_lease` | RG01, RG08 |
| A05 | Activer | `guard_activate`, `effect_activate` | RG01, RG09, RG14 |
| A06 | Appeler | `issue_rent_call`, `issue_all` | RG02–RG04 |
| A07 | Relancer | `send_reminders` | RG10 |
| A08 | Encaisser | `receive_payment`, `pay_rent` | RG05 |
| A10 | Relevé | `build_statement`, `statement_flow` | RG13 |
| A13 | Copier l'entrée | `copy_entry_items` | RG09 |
| A14 | Retenues | `compare_inspections`, `deduct_degradations` | RG08, RG09 |
| A16 | Restituer | `refund_deposit` | RG08 |
| B05 | Régulariser | `settle_charges` | RG11 |
