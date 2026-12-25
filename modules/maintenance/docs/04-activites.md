# 35 Maintenance — Étape 4 : activités

## Processus 1 — Correctif (de la panne à la validation)

```mermaid
flowchart TD
  subgraph Employé
    A01[Signaler une panne] --> E1((⚡ maintenance.request_created))
  end
  subgraph Chef d'équipe
    E1 --> D1{Fondée ?}
    D1 -- Non --> A02[Refuser avec motif] --> E2((⚡ request_rejected))
    D1 -- Oui --> A03[Accepter : OT correctif créé] --> A04[Planifier : technicien, date]
    A04 --> E3((⚡ work_order_planned))
  end
  subgraph Technicien
    E3 --> A05[Démarrer] --> D2{Arrête l'équipement ?}
    D2 -- Oui --> A05b[Équipement En panne]
    D2 -- Non --> A06
    A05b --> A06[Opérations, temps, pièces]
    A06 --> D3{Bloqué ?}
    D3 -- Oui --> A07[Suspendre avec motif] --> A08[Reprendre] --> A06
    D3 -- Non --> A09[Terminer : rapport, ⚙ P06 codes défaillance]
  end
  subgraph Responsable
    A09 --> D4{⚙ P05 validation ?}
    D4 -- Oui --> D5{Conforme ?}
    D5 -- Oui --> A10[Valider] --> E4((⚡ work_order_validated))
    D5 -- Non --> A11[Rouvrir avec motif] --> A06
    D4 -- Non --> E4
  end
```

## Processus 2 — Préventif et réglementaire

```mermaid
flowchart TD
  T[Tâche quotidienne 06:00] --> D1{Plan actif échu ? ⚙ P07 avance ou seuil compteur atteint}
  D1 -- Non --> F[Fin]
  D1 -- Oui --> D2{OT ouvert pour ce plan ?}
  D2 -- Oui --> F
  D2 -- Non --> A12[Créer l'OT depuis la gamme] --> E5((⚡ preventive_generated))
  E5 --> A04[Planifier] --> A05[Exécuter] --> A09[Terminer] --> A13[Plan : dernière réalisation, prochaine échéance RG11]
  R[Relevé de compteur A14] --> D1
```

## Tableau des activités

| Code | Activité | Acteur | F | Règles | Param. | Service | Événement |
|------|----------|--------|---|--------|--------|---------|-----------|
| A01 | Signaler | Employé | F06 | — | P02, P09 | `create_request` | request_created |
| A02 | Refuser | Chef | F07 | RG08 | — | `reject_request` | request_rejected |
| A03 | Accepter | Chef | F07 | RG07, RG08 | P01 | `accept_request` | work_order_created |
| A04 | Planifier | Chef | F08 | — | P08 | `plan_work_order` | work_order_planned |
| A05 | Démarrer | Technicien | F09 | RG09 | — | `start_work_order` | work_order_started |
| A06 | Opération, temps, pièce | Technicien | F09 | RG10 | P04 | `record_operation`, `add_labor`, `add_part_usage` | — |
| A07 | Suspendre | Technicien | F09 | — | — | `hold_work_order` | work_order_held |
| A08 | Reprendre | Technicien | F09 | — | — | `resume_work_order` | work_order_started |
| A09 | Terminer | Technicien | F10 | RG09, RG11–RG14 | P05, P06 | `complete_work_order` | work_order_completed |
| A10 | Valider | Responsable | F11 | RG15 | — | `validate_work_order` | work_order_validated |
| A11 | Rouvrir | Responsable | F11 | — | — | `reopen_work_order` | work_order_reopened |
| A12 | Générer le préventif | Système | F15 | RG16 | P07 | `generate_due_preventive` | preventive_generated |
| A13 | Mettre à jour le plan | Système | F14 | RG11 | — | dans `complete_work_order` | — |
| A14 | Relever un compteur | Technicien | F04 | RG04, RG06 | P10 | `record_meter_reading` | meter_read |
| A15 | Créer un équipement | Responsable | F02 | RG01–RG03 | P03 | `create_equipment` | equipment_created |
| A16 | Changer l'état / déplacer | Responsable | F03 | RG04, RG05 | — | `set_equipment_status`, `scrap_equipment`, `move_equipment` | equipment_* |
| A17 | Annuler un OT | Chef | F12 | — | — | `cancel_work_order` | work_order_cancelled |
| A18 | Créer un OT direct | Chef | F08 | RG04 | P01 | `create_work_order` | work_order_created |
