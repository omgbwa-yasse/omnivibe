# 38 Qualité — Activités

```mermaid
flowchart TD
  subgraph Employé
    A01[Déclarer NC / réclamation] --> E1((⚡ quality.nc_declared))
  end
  subgraph Responsable NC / pilote
    A02[Démarrer l'analyse] --> A03[Correction, traitement, cause racine]
    A03 --> D1{Gravité ≥ ⚙ P03 et cause vide ?}
    D1 -- Oui --> X1[Refus RG02]
    D1 -- Non --> A04[Ajouter actions ⚙ P04 ⚙ P05] --> E2((⚡ quality.action_assigned))
  end
  subgraph Responsable action
    A05[Démarrer] --> A06[Réaliser + compte rendu]
    A06 --> D2{Toutes terminées ? RG03}
    D2 -- Oui --> E3((⚡ quality.nc_to_verify))
  end
  subgraph Vérificateur
    E3 --> A07[Vérifier l'efficacité RG04]
    A07 --> D3{Efficace ?}
    D3 -- Non --> A04
    D3 -- Oui, toutes --> A08[NC close] --> E4((⚡ quality.nc_closed))
  end
  subgraph Système quotidien
    A10[Relancer les actions en retard ⚙ P07] --> E5((⚡ quality.action_overdue))
  end
  subgraph Direction
    A11[Préparer la revue] --> A12[Tenir : entrées figées, décisions → actions]
  end
```

| Code | Activité | Service | Événement |
|------|----------|---------|-----------|
| A01 | Déclarer | `create_nonconformity` | quality.nc_declared |
| A02 | Démarrer l'analyse | `start_analysis` | quality.nc_analysis_started |
| A03 | Analyser | `update_analysis` | — |
| A04 | Ajouter une action | `create_action` | quality.action_assigned |
| A05 | Démarrer une action | `start_action` | — |
| A06 | Réaliser | `complete_action` | quality.action_done, quality.nc_to_verify |
| A07 | Vérifier | `verify_action` | quality.action_verified |
| A08 | Clore | (automatique dans `verify_action`) / `close_minor` | quality.nc_closed |
| A09 | Annuler NC / action | `cancel_nonconformity`, `cancel_action` | quality.nc_cancelled |
| A10 | Relancer | `remind_overdue` | quality.action_overdue |
| A11 | Préparer une revue | `create_review` | — |
| A12 | Tenir la revue | `hold_review`, `add_decision` | quality.review_held |
| A13 | Processus, objectifs, mesures | `create_process`, `create_objective`, `record_measurement` | — |
