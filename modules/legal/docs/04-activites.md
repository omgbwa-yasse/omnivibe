# 117 Affaires juridiques — Activités

## Demande de conseil
```mermaid
flowchart TD
  subgraph Salarié
    A01[Poser la question] --> E1((⚡ legal.advice_requested))
  end
  subgraph Responsable juridique
    E1 --> A02[Désigner un juriste] --> E2((⚡ legal.matter_assigned))
  end
  subgraph Juriste
    E2 --> A03[Analyser, noter au journal] --> A04[Rédiger l'avis RG07] --> A05[Clôturer : avis rendu] --> E3((⚡ legal.matter_closed))
  end
  E3 --> N[Le demandeur lit l'avis]
```

## Contentieux
```mermaid
flowchart TD
  subgraph Juriste
    B01[Ouvrir le dossier ⚙ P01] --> B02[Parties, équipe, avocat]
    B02 --> B03[Risque, montant réclamé, provision]
    B03 --> D1{Risque probable ? ⚙ P06}
    D1 -- Oui, provision 0 --> X1[Refus RG04]
    D1 -- Sinon --> E4((⚡ legal.provision_changed))
    B02 --> B04[Audience] --> D2{Résultat}
    D2 -- Tenue --> B05[Compte rendu]
    D2 -- Renvoi --> B06[Nouvelle audience liée RG05] --> B04
    B02 --> B07[Délais de procédure]
    B05 --> D3{Décision rendue ?}
    D3 -- Non --> B04
    D3 -- Oui --> B08[Clôturer : issue, montant RG06 ⚙ P04] --> E5((⚡ legal.matter_closed))
  end
  subgraph Système quotidien
    S1[Rappels délais ⚙ P03 / audiences ⚙ P05 / revues ⚙ P07] --> E6((⚡ deadline_reminder, deadline_overdue, hearing_reminder, review_due))
  end
```

| Code | Activité | Service | Événement |
|------|----------|---------|-----------|
| A01 | Demander un conseil | `request_advice` | legal.advice_requested |
| A02 | Désigner le juriste | `assign_matter` | legal.matter_assigned |
| B01 | Ouvrir un dossier | `open_matter` | legal.matter_opened |
| B02 | Parties, équipe | `add_party`, `remove_party`, `set_members` | — |
| B03 | Risque et provision | `update_matter` | legal.provision_changed |
| B04–B06 | Audiences | `add_hearing`, `hold_hearing`, `postpone_hearing`, `cancel_hearing` | — |
| B07 | Délais | `add_deadline`, `complete_deadline`, `drop_deadline` | — |
| — | Frais | `add_cost`, `mark_cost_paid` | — |
| A03 | Journal | `add_note` | — |
| A05/B08 | Clôturer | `close_matter` | legal.matter_closed |
| — | Suspendre, reprendre, réouvrir, annuler | `suspend_matter`, `resume_matter`, `reopen_matter`, `cancel_matter` | legal.matter_reopened |
| S1 | Rappels | `daily` | legal.deadline_reminder, legal.deadline_overdue, legal.hearing_reminder, legal.review_due |
