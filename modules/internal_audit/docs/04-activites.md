# 118 Audit interne — Activités

## Processus : du plan à la clôture
```mermaid
flowchart TD
  subgraph Responsable de l'audit
    A01[Mettre à jour l'univers d'audit] --> A02[Créer le plan de l'année]
    A02 --> A03[Créer les missions]
    A03 --> D1{⚙ P02 indépendance respectée ?}
    D1 -- Non --> A03
    D1 -- Oui --> E1((⚡ audit_planned))
    A02 --> A04[Approuver le plan]
  end
  subgraph Équipe d'audit
    E1 --> A05[Lancer : programme type copié]
    A05 --> A06[Réaliser les contrôles]
    A06 --> A07[Rédiger les constats]
    A07 --> D2{Points « à faire » ?}
    D2 -- Oui --> A06
    D2 -- Non --> A08[Rapport provisoire + opinion]
    A08 --> E2((⚡ report_drafted))
  end
  subgraph Audité
    E2 --> A09{D'accord ?}
    A09 -- Oui --> A10[Proposer des actions]
    A09 -- Non --> A11[Accepter le risque, motiver]
  end
  subgraph Responsable de l'audit
    A10 --> D3{⚙ P03 toutes les réponses ?}
    A11 --> D3
    D3 -- Non --> E7((⚡ response_overdue))
    D3 -- Oui --> A12[Émettre le rapport définitif]
    A12 --> E3((⚡ report_issued))
  end
  A07 -. module 38 actif .-> A13[Ouvrir une non-conformité Qualité]
```

## Processus : suivi des actions
```mermaid
flowchart TD
  subgraph Porteur
    B01[Action ouverte] --> B02[Réaliser, fournir la preuve]
    B02 --> E5((⚡ action_implemented))
  end
  subgraph Tâche quotidienne
    B01 --> D1{Échéance dans ⚙ P04 jours ?}
    D1 -- Oui --> E4((⚡ action_reminder))
    B01 --> D2{Échéance dépassée ?}
    D2 -- Oui --> E6((⚡ action_overdue))
  end
  subgraph Auditeur
    E5 --> D3{⚙ P06 vérification ?}
    D3 -- Oui --> B03{Preuve suffisante ?}
    B03 -- Oui --> B04[Vérifiée]
    B03 -- Non --> B01
  end
  subgraph Responsable de l'audit
    B04 --> B05[Clore la mission]
  end
```

## Tableau des activités
| Code | Activité | Acteur | Fonction | Service | Événement |
|------|----------|--------|----------|---------|-----------|
| A01 | Maintenir l'univers | Responsable | F01 | `references.save_area` | — |
| A02 | Créer le plan | Responsable | F02 | `plans.create_plan` | — |
| A03 | Créer une mission | Responsable | F03, F04 | `audits.create_audit`, `audits.set_team` | `audit_planned` |
| A04 | Approuver le plan | Responsable | F02 | `plans.approve_plan` | — |
| A05 | Lancer | Équipe | F05 | `audits.start_audit` | `audit_started` |
| A06 | Contrôler | Équipe | F06 | `fieldwork.add_check`, `fieldwork.record_check` | — |
| A07 | Constater | Équipe | F07 | `fieldwork.add_finding`, `fieldwork.update_finding` | — |
| A08 | Rapport provisoire | Responsable de mission | F08 | `audits.draft_report` | `report_drafted` |
| A09–A11 | Répondre, proposer des actions | Audité | F08, F11 | `followup.respond`, `followup.add_action` | — |
| A12 | Émettre le rapport définitif | Responsable | F08 | `audits.issue_report` | `report_issued` |
| A13 | Non-conformité Qualité | Équipe | F13 | `fieldwork.raise_nonconformity` | (module 38) |
| B02 | Réaliser une action | Porteur | F11 | `followup.implement_action` | `action_implemented` |
| B03 | Vérifier une action | Équipe | F11 | `followup.verify_action` | — |
| B05 | Clore | Responsable | F09 | `audits.close_audit` | `audit_closed` |
| — | Rappels | Tâche | F12 | `followup.daily` | `action_reminder`, `action_overdue`, `response_overdue` |
