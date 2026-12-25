# 24 Marketing — Diagrammes d'activités

```mermaid
flowchart TD
  subgraph Chargé marketing
    A01[Rédiger : segment / liste, modèle, A/B] --> A02[Aperçu de l'audience]
    A02 --> D1{⚙ P01 validation ?}
    D1 -- oui --> A03[Soumettre ⚡ marketing.campaign.submitted]
    D1 -- non --> A05
  end
  subgraph Responsable marketing
    A03 --> D2{⚙ P02 auteur ≠ valideur}
    D2 --> A04{Décision}
    A04 -- refus motivé --> A01
    A04 -- validée ⚡ approved --> A05{Maintenant ou plus tard ?}
  end
  subgraph Système
    A05 -- programmer --> A06[marketing_send à l'heure prévue]
    A05 -- envoyer --> A07
    A06 --> A07[Audience RG11 : consentement ⚙ P03, exclusion, fréquence ⚙ P04, quota ⚙ P05]
    A07 --> A08[Variantes A/B, liens suivis ⚙ P10, pixel ⚙ P09, désinscription RG13]
    A08 --> E1((⚡ marketing.campaign.sent))
  end
  subgraph Destinataire
    E1 --> B01[Ouvre : pixel]
    B01 --> B02[Clique : redirection]
    B02 --> D3{⚙ P07 et pas encore piste ?}
    D3 -- oui --> B03[Piste CRM ⚡ marketing.lead.generated]
    E1 --> B04[Se désinscrit en un clic ⚡ recipient.unsubscribed]
  end
  B03 --> C01[CRM : piste notée, attribuée, convertie, gagnée]
  C01 --> C02[ROI de la campagne RG15]
```

```mermaid
flowchart TD
  I1[Idée] --> I2[Brouillon] --> I3[En relecture]
  I3 -- relecteur ≠ auteur ⚙ P02 --> I4[Validée]
  I3 -- refus motivé --> I2
  I4 --> I5[Publiée : lien, portée, interactions]
  I2 -- ⚙ P11 = non --> I5
```

| Code | Activité | Service |
|------|----------|---------|
| A02 | Aperçu de l'audience | `preview_audience`, `audience` |
| A03–A04 | Soumettre, valider, refuser | `guard_submit`, `guard_approve` |
| A06 | Programmer et envoyer à l'heure | `guard_schedule`, `send_due` |
| A07–A08 | Envoyer | `guard_send`, `effect_send`, `_deliver`, `render` |
| B01–B03 | Ouverture, clic, piste | `track_open`, `track_click` |
| B04 | Désinscription | `unsubscribe` |
| C02 | ROI | `refresh_stats`, `stats` |
| I3–I5 | Calendrier | `guard_content_approve`, `guard_publish`, `record_results` |
