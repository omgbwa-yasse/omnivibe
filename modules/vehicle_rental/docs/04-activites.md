# 63 Location de véhicules — Activités

```mermaid
flowchart TD
  subgraph Comptoir
    A01[Devis F04] --> A02[Réservation]
    A02 --> D1{⚙ P15 confirmée à temps ?}
    D1 -- Non --> X1[Annulée par la tâche]
    D1 -- Oui --> A03[Confirmer : véhicule affecté RG01]
    A03 --> E1((⚡ reservation.confirmed))
    A03 --> A04[Convertir en contrat, conducteur RG02 RG11]
    A04 --> A05[État des lieux de départ signé]
    A05 --> D2{Documents RG12, agence RG17 ?}
    D2 -- Non --> X2[Départ refusé]
    D2 -- Oui --> A06[Ouvrir : caution, franchise]
    A06 --> E2((⚡ agreement.opened))
    A06 --> A07[Prolongation RG15]
    A06 --> A08[État des lieux de retour]
    A08 --> A09[Retour : prix, dommages RG14, facture]
    A09 --> E3((⚡ agreement.returned))
  end
  subgraph Chef d'agence
    A09 --> A10{Dommage ou contravention en suspens ?}
    A10 -- Non --> A11[Restituer la caution ⚙ P08]
    A10 -- Oui --> A12[Facturer / renoncer / retenir]
    A13[Contravention reçue] --> A14{Contrat à l'heure ?}
    A14 -- Oui --> A15[Refacturer + frais ⚙ P10 / désigner]
    A14 -- Non --> A16[Payée par l'entreprise]
  end
  subgraph Flotte
    A17[Immobilisation] --> D3{⚙ P16 et garage installé ?}
    D3 -- Oui --> G1[Ordre de réparation 49]
    G1 --> E4((⚡ garage.order.delivered))
    E4 --> A18[Immobilisation close, véhicule disponible]
    D3 -- Non --> A18
    A19[Transfert : départ → arrivée RG17]
  end
```

| Code | Activité | Acteur | F | Règles | Paramètres | Événement |
|---|---|---|---|---|---|---|
| A01 | Devis | Agent | F04 | RG03, RG08–RG10 | P04 | — |
| A02 | Réserver | Agent | F06 | RG01 | P01 | — |
| A03 | Confirmer | Agent | F06 | RG01, RG11 | P15 | reservation.confirmed |
| A04 | Convertir | Agent | F07 | RG01, RG02, RG10, RG11 | P02, P06 | — |
| A05 | État des lieux de départ | Agent, client | F08 | RG05 | — | — |
| A06 | Ouvrir | Agent | F08 | RG05, RG12, RG13, RG17, RG19 | P07, P09, P14 | agreement.opened |
| A07 | Prolonger | Agent | F10 | RG15 | P12 | — |
| A08 | État des lieux de retour | Agent | F09 | RG04 | — | — |
| A09 | Retour | Agent | F09 | RG03, RG04, RG06, RG08–RG10, RG14 | P03, P04, P11 | agreement.returned |
| A11 | Restituer la caution | Chef d'agence, tâche | F12 | RG13 | P08 | deposit.released |
| A12 | Décider un dommage | Chef d'agence | F11 | RG14 | P11 | damage.charged |
| A15 | Refacturer une contravention | Chef d'agence | F13 | RG16 | P10 | fine.recharged |
| A17 | Immobiliser | Flotte | F15 | RG18 | P16 | vehicle.unavailable |
| A18 | Remettre en location | Flotte, garage | F15 | RG18, RG19 | P13 | vehicle.available |
| A19 | Transférer | Convoyeur | F14 | RG17 | — | transfer.arrived |
