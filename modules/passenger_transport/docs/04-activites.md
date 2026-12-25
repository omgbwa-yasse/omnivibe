# 64 Transport de voyageurs — Activités

```mermaid
flowchart TD
  subgraph Exploitation
    A01[Horaires-types] --> A02[Départs générés RG11]
    A02 --> A03[Équipage RG10]
  end
  subgraph Guichet
    A04[Réserver une place RG13] --> A05[Vendre le billet RG01 RG02 RG03]
    A05 --> E1((⚡ ticket.sold))
    A05 --> A06[Bagages RG14]
    A07[Enregistrer un colis RG07] --> A08[Payer le colis]
  end
  subgraph Quai
    A09[Embarquement : scan RG05] --> D1{Équipage et documents RG10 RG12 ?}
    D1 -- Non --> X1[Départ refusé]
    D1 -- Oui --> A10[Départ : absents, colis chargés]
    A10 --> A11[Arrivée : km, colis arrivés]
    A11 --> E2((⚡ parcel.arrived))
  end
  subgraph Agence d'arrivée
    E2 --> A12[Retrait par code RG08, garde RG16]
  end
  subgraph Chef d'agence
    A13[Versement du jour] --> D2{Écart ≤ ⚙ P19 ?}
    D2 -- Oui --> A14[Valider]
    D2 -- Non --> A15[Contester avec motif] --> A14
  end
```

| Code | Activité | F | Règles | Événement |
|---|---|---|---|---|
| A01–A02 | Générer les départs | F02 | RG11 | — |
| A03 | Affecter l'équipage | F06 | RG10 | — |
| A04 | Réserver une place | F04 | RG13 | — |
| A05 | Vendre | F03 | RG01–RG03, RG09, RG17 | ticket.sold |
| A06 | Bagages | F09 | RG14 | — |
| A07–A08 | Colis | F10 | RG07 | — |
| A09 | Embarquer | F08 | RG05 | — |
| A10 | Partir | F07 | RG10, RG12 | trip.departed |
| A11 | Arriver | F07 | RG05 | trip.arrived, parcel.arrived |
| A12 | Remettre un colis | F10 | RG08, RG16 | parcel.delivered |
| A13–A15 | Versement | F11 | RG15 | cash.gap, cash.validated |
