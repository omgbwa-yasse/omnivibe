# 49 Garage — Diagrammes d'activités

## A. Du rendez-vous à la livraison

```mermaid
flowchart TD
  subgraph Réceptionnaire
    A01[Rendez-vous sur un pont] -->|RG19| A02[Arrivée : OR ouvert]
    A00[Client sans rendez-vous] --> A02b[OR ouvert]
    A02 --> A03[Réception : état des lieux signé]
    A02b --> A03
    A03 --> D0{Rappel constructeur ?}
    D0 -- Oui --> A03r[Ajouter l'opération de la campagne]
    D0 -- Non --> A04
    A03r --> A04[Opérations au barème, pièces]
    A04 --> D1{Total ≥ ⚙ P03 ?}
    D1 -- Oui --> A05[Devis v1 ⚡ garage.order.quoted]
    A05 --> D2{Client accepte ?}
    D2 -- Non --> A06[Annuler, motif]
    D2 -- Oui --> A07[Accord ⚡ garage.order.approved]
    D1 -- Non --> A08
    A07 --> A08
  end
  subgraph Atelier
    A08[Démarrer : pont libre RG11] --> A09[Pointer / dépointer RG10]
    A09 --> D3{Pièce manquante ?}
    D3 -- Oui --> A10[Demande → commande 18 → attente RG12]
    A10 --> A11[Réception de la pièce : reprise]
    A11 --> A09
    D3 -- Non --> D4{Travaux en plus ?}
    D4 -- Oui --> A12[Nouvelle version du devis ⚡ garage.quote.revised]
    A12 --> A09
    D4 -- Non --> A13[Terminer : RG09 RG13, stock RG04, km RG05]
  end
  subgraph Chef d'atelier
    A13 --> A14{Contrôle qualité ⚙ P09 P10}
    A14 -- Échec --> A09
  end
  subgraph Réceptionnaire
    A14 -- Réussi --> A15[Courtoisie rendue RG15]
    A15 --> A16[Livrer : facture 17, garanties RG07 ⚡ garage.order.delivered]
  end
```

## B. Après-vente

```mermaid
flowchart TD
  N1[Nuit : garage_daily] --> N2[Rappels dus RG17]
  N2 --> N3[Envoyer ⚡ garage.service.due]
  N3 --> N4[Client prend rendez-vous]
  N1 --> N5[Devis expirés RG08]
  C1[Client revient : panne] --> C2{Garantie en cours ? RG16}
  C2 -- Non --> C3[OR payant]
  C2 -- Oui --> C4[Accepter ⚡ garage.warranty.accepted]
  C4 --> C5[OR gratuit, origine garantie]
  R1[Campagne constructeur] --> R2[Scanner la base RG18] --> R3[Véhicules à prévenir]
```

## Tableau des activités

| Code | Activité | Acteur | F | Règles | Paramètres | Service | Événement |
|---|---|---|---|---|---|---|---|
| A01 | Prendre un rendez-vous | Réceptionnaire | F02 | RG19 | — | `validate_booking` | — |
| A02 | Arrivée | Réceptionnaire | F03 | RG01 | P18 | `effect_arrive`, `new_order` | — |
| A03 | Réception | Réceptionnaire, client | F04 | RG02, RG18 | — | `checkin` | — |
| A04 | Opérations et pièces | Réceptionnaire | F07 | RG02, RG12 | P02, P04 | `validate_job`, `sync_job_line`, `add_catalogue_parts` | — |
| A05 | Devis | Réceptionnaire | F06 | RG08 | P07 | `guard_quote`, `make_quote` | `garage.order.quoted` |
| A07 | Accord | Client | F06 | RG08 | — | `guard_approve`, `accept_quote` | `garage.order.approved` |
| A08 | Démarrer | Chef d'atelier | F05 | RG03, RG11 | P03 | `guard_start` | `garage.order.started` |
| A09 | Pointer | Mécanicien | F08 | RG10 | — | `clock_in`, `clock_out`, `finish_job` | — |
| A10 | Pièce manquante | Magasinier | F09 | RG12 | — | `order_part`, `receive_part` | — |
| A12 | Nouvelle version | Réceptionnaire | F06 | RG08, RG09 | P08 | `requote` | `garage.quote.revised` |
| A13 | Terminer | Chef d'atelier | F05 | RG04, RG05, RG09, RG10, RG13 | P05, P19 | `guard_finish`, `effect_done` | `garage.order.done` |
| A14 | Contrôle qualité | Chef d'atelier | F11 | RG14 | P09, P10 | `quality_check` | — |
| A16 | Livrer | Réceptionnaire | F12 | RG06, RG07, RG14, RG15 | P06, P20 | `guard_deliver`, `effect_deliver` | `garage.order.delivered` |
| C4 | Retour sous garantie | Chef d'atelier | F13 | RG16 | — | `validate_claim`, `effect_accept_claim` | `garage.warranty.accepted` |
| N2 | Rappels | Tâche de nuit | F14 | RG17 | P12, P13 | `due_reminders`, `send_reminder` | `garage.service.due` |
| R2 | Campagne | Chef d'atelier | F17 | RG18 | — | `scan_recalls`, `match_recalls` | — |
| L1 | Courtoisie | Réceptionnaire | F16 | RG15 | P15, P16 | `validate_loan`, `return_loan` | — |
