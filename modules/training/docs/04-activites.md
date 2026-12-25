# 129 Formation et compétences — Étape 4 : diagrammes d'activités

## Besoin → plan → session → preuves

```mermaid
flowchart TD
  subgraph Salarié
    A01[Demander une formation] --> D1{⚙ P05 validation manager ?}
  end
  subgraph Manager
    D1 -- Oui --> A02[Valider ou refuser avec motif]
    A10[Évaluer les compétences de l'équipe]
  end
  subgraph Système
    G1[Écarts emploi × compétences] --> A03[Besoins « écart » RG06]
    Q1[Échéance d'habilitation à J-préavis ⚙ P13] --> A04[Besoin « réglementaire » + N05]
  end
  subgraph Responsable formation
    D1 -- Non --> A05
    A02 --> A05[Arbitrer]
    A03 --> A05
    A04 --> A05
    A05 --> A06[Inscrire au plan annuel]
    A06 --> A07[Créer la session, créneaux ⚙ P15]
    A07 --> A08[Inscrire ; liste d'attente ⚙ P07 RG09]
    A08 --> A09[Confirmer → convocations N02]
    A09 --> A11[Émargement par demi-journée]
    A11 --> A12[Clôturer]
  end
  A12 --> D2{Présence ≥ seuil ⚙ P03 et note ≥ seuil ? RG13}
  D2 -- Oui --> E1[Habilitation délivrée ⚡ training.qualification_granted]
  D2 -- Oui --> E2[Attestation numérotée sans trou + empreinte]
  D2 -- Oui --> E3{⚙ P04 automatique ?}
  E3 -- Non --> A10
  E3 -- Oui --> E4[Niveau de compétence mis à jour]
  D2 -- Non --> E5[Échoué / absent]
  A12 --> E6[Évaluations à chaud ⚙ P10 et à froid ⚙ P09]
  A12 --> E7((⚡ training.session_closed))
```

## Habilitations et planning

```mermaid
flowchart TD
  T[Tâche quotidienne 06:00] --> N{Échéance - préavis atteinte ?}
  N -- Oui --> B[Besoin de recyclage unique + N05]
  T --> X{Échéance dépassée ?}
  X -- Oui --> Y[Statut expirée ⚡ training.qualification_expired + N06]
  P[Planning 78 : affecter un poste qualifié] --> H{has_qualification ?}
  H -- Non --> K{Type bloquant ? D2}
  K -- Oui --> R[Affectation refusée RG11]
  K -- Non --> W[Avertissement]
```

| Code | Activité | Acteur | F | Règles | Paramètres | Service |
|------|----------|--------|---|--------|------------|---------|
| A01–A02 | Demande et validation | Salarié, manager | F11 | RG06 | P05 | `needs.request_need`, `decide_need` |
| A03 | Besoins depuis les écarts | Responsable | F04 | RG05, RG06 | — | `skills.needs_from_gaps` |
| A04 | Recyclage | Système | F09 | RG06, RG07 | P13 | `qualifications.run` |
| A06 | Plan | Responsable | F12 | RG11 | — | `needs.create_plan`, `add_line`, `plan_action`, `copy_plan` |
| A07–A09 | Session, inscriptions | Responsable, manager, salarié (P06) | F13, F14 | RG09, RG10, RG12 | P06, P07, P15 | `sessions.create_session`, `enroll`, `withdraw`, `session_action` |
| A11 | Émargement | Responsable, formateur | F15 | RG14 | — | `sessions.mark_attendance` |
| A12 | Clôture | Responsable | F15, F19 | RG13, RG16 | P03, P04 | `sessions.close_session` |
| A10 | Évaluer, valider | Manager | F05, F18 | RG03, RG04 | P04 | `skills.assess`, `decide`, `evaluations.submit` |
