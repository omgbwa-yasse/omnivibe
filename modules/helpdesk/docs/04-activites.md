# 134 Helpdesk — Étape 4 : activités

```mermaid
flowchart TD
  subgraph Employé
    A01[Ouvrir un ticket] --> E1((⚡ ticket_created))
  end
  subgraph Responsable support
    E1 --> A02[Affecter équipe et agent] --> E2((⚡ ticket_assigned))
  end
  subgraph Agent
    E2 --> A03[Prendre en charge] --> D1{Information manquante ?}
    D1 -- Oui --> A04[Mettre en attente + commentaire public] --> A05[Le déclarant répond : reprise RG07] --> A03b[Traiter]
    D1 -- Non --> A03b
    A03b --> A06[Résoudre avec la solution] --> E3((⚡ ticket_resolved))
  end
  subgraph Employé
    E3 --> D2{Résolu ?}
    D2 -- Oui --> A07[Clôturer et noter ⚙ P08]
    D2 -- Non --> A08[Rouvrir avec motif ⚙ P04] --> A03b
  end
  T[Tâche quotidienne] --> A09[Clôture auto ⚙ P03]
```

| Code | Activité | Service | Événement |
|------|----------|---------|-----------|
| A01 | Ouvrir | `tickets.create_ticket` | ticket_created |
| A02 | Affecter | `assign_ticket` | ticket_assigned |
| A03 | Prendre en charge | `start_ticket` | ticket_started |
| A04 | Mettre en attente | `wait_ticket` | ticket_waiting |
| A05 | Commenter | `add_comment` | comment_added |
| A06 | Résoudre | `resolve_ticket` | ticket_resolved |
| A07 | Clôturer | `close_ticket` | ticket_closed |
| A08 | Rouvrir | `reopen_ticket` | ticket_reopened |
| A09 | Clôture automatique | `auto_close` | ticket_closed |
| A10 | Annuler | `cancel_ticket` | ticket_cancelled |
| A11 | Créer un équipement | `assets.create_asset` | asset_created |
| A12 | Attribuer / restituer | `assign_asset`, `return_asset` | asset_assigned, asset_returned |
| A13 | Réparation / réforme | `set_asset_status`, `retire_asset` | asset_status_changed |
| A14 | Créer une licence | `licenses.create_license` | — |
| A15 | Attribuer / libérer un poste | `assign_seat`, `release_seat` | license_seat_changed |
| A16 | Alerter des échéances | `expiring_licenses` | license_expiring |
