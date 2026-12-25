# 77 Interventions terrain — Activités

```mermaid
flowchart TD
  subgraph Demandeur
    A01[Demander : client, site, type, priorité] --> E1((⚡ field_service.intervention_requested))
  end
  subgraph Planificateur
    A02[Choisir technicien + créneau] --> D1{Actif et compétent ? RG03}
    D1 -- Non --> X1[Refus]
    D1 -- Oui --> D2{Chevauchement ? ⚙ P03 RG02}
    D2 -- Oui --> X2[Refus]
    D2 -- Non --> A03[Planifiée] --> E2((⚡ intervention_scheduled))
  end
  subgraph Technicien
    A04[Partir] --> A05[Arriver : heure + GPS ⚙ P04 RG09]
    A05 --> D3{Intervention possible ?}
    D3 -- Non --> A06[Visite manquée : motif RG07] --> E3((⚡ visit_failed)) --> A02
    D3 -- Oui --> A07[Rapport, checklist RG05, pièces]
    A07 --> D4{Signature exigée ?}
    D4 -- Oui --> A08[Signature ou absence motivée RG04]
    D4 -- Non --> A09
    A08 --> A09[Terminée] --> E4((⚡ intervention_done))
  end
  subgraph Planificateur
    E4 --> A10[Valider : temps, facturable] --> E5((⚡ intervention_closed : lignes facturables))
    A11[Annuler : motif]
  end
  subgraph Système 9 h
    A12[Non commencées / en retard ⚙ P06] --> E6((⚡ intervention_late))
  end
```

| Code | Activité | Service | Événement |
|------|----------|---------|-----------|
| A01 | Demander | `request_intervention` (public) | field_service.intervention_requested |
| A02/A03 | Planifier, replanifier | `schedule_intervention` | field_service.intervention_scheduled |
| A04 | Partir | `start_travel` | field_service.intervention_started |
| A05 | Arriver | `arrive` | — |
| A06 | Visite manquée | `fail_visit` | field_service.visit_failed |
| A07–A09 | Terminer | `complete_intervention` | field_service.intervention_done |
| A10 | Valider | `validate_intervention` | field_service.intervention_closed |
| A11 | Annuler | `cancel_intervention` | field_service.intervention_cancelled |
| A12 | Relancer | `remind_late` | field_service.intervention_late |
| A13 | Sites, types, techniciens | `create_site`, `update_site`, `save_technician` | — |
