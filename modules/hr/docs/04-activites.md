# 31 Dossiers RH — Diagrammes d'activités

## P1 — Embauche (F03, F06, F10)

```mermaid
flowchart TD
  subgraph Chargé RH
    A01[Saisir l'identité] --> D1{Doublon possible ?}
    D1 -- Oui --> A02[Confirmer qu'il ne s'agit pas d'un doublon]
    D1 -- Non --> A03
    A02 --> A03[Créer l'employé : matricule ⚙ P01]
    A03 --> E1((⚡ hr.employee_created))
    A03 --> A04[Créer le contrat : type, emploi, unité, salaire]
    A04 --> D2{Salaire < grille ?}
    D2 -- Oui --> D3{⚙ P22}
    D3 -- block --> X1[Refus RG10]
    D3 -- warn --> A05
    D2 -- Non --> A05[Joindre les pièces]
  end
  subgraph Responsable RH
    A05 --> D4{⚙ P12 pièces bloquantes manquantes ?}
    D4 -- Oui --> X2[Refus RG25]
    D4 -- Non --> A06[Signer le contrat]
    A06 --> E2((⚡ hr.contract_signed))
    A06 --> D5{Date de début ≤ aujourd'hui ?}
    D5 -- Oui --> A07[Activer : employé en essai ou actif]
    D5 -- Non --> A08[Activation par la tâche nocturne hr_daily]
    A08 --> A07
    A07 --> E3((⚡ hr.employee_hired))
    A07 --> A09[Check-list ONBOARD, tâches module 12]
  end
  R[⚡ recruitment.hired] --> A01
```

## P2 — Avenant (F07)

```mermaid
flowchart TD
  A10[Créer l'avenant] --> D1{⚙ P10 approbation ?}
  D1 -- Oui --> A11[Approuver : responsable RH ≠ auteur SoD1]
  D1 -- Non --> A12
  A11 --> A12[Signer]
  A12 --> A13[Appliquer à la date d'effet]
  A13 --> E((⚡ hr.amendment_applied))
```

## P3 — Mouvement de carrière (F11, F12)

```mermaid
flowchart TD
  A20[Créer le mouvement] --> D1{Type dans ⚙ P11 ?}
  D1 -- Oui --> A21[Soumettre] --> A22{Approuvé ?}
  A22 -- Non --> X[Rejeté]
  A22 -- Oui --> A23
  D1 -- Non --> A23[Appliquer]
  A23 --> D2{Change salaire, grille, emploi ?}
  D2 -- Oui --> A24[Avenant système créé et appliqué]
  D2 -- Non --> E
  A24 --> E((⚡ hr.movement_applied))
  S[hr_propose_steps mensuel] -->|propositions d'échelon| A20
```

## P4 — Sortie (F14)

```mermaid
flowchart TD
  A30[Ouvrir la sortie : motif] --> D1{Suspension protégée en cours ?}
  D1 -- Oui et motif non autorisé --> X[Refus RG22]
  D1 -- Non --> A31[Préavis proposé par ancienneté]
  A31 --> A32[Notifier] --> A33[Approuver : SoD2]
  A33 --> A34[Confirmer à la date effective]
  A34 --> A35[Contrat terminé, employé sorti, check-list OFFBOARD]
  A35 --> D2{⚙ P13 = 0 ?}
  D2 -- Oui --> A36[Compte désactivé immédiatement]
  D2 -- Non --> A37[Désactivation différée]
  A35 --> E((⚡ hr.employee_left))
```

## P5 — Tâches planifiées (F22)

`hr_daily` : activation des contrats futurs, fin d'essai (⚙ P06), alertes N04, N05 (⚙ P03, P16), N07 (⚙ P04). `hr_anonymize` hebdomadaire : anonymisation après ⚙ P17.

## Tableau des activités

| Code | Activité | Acteur | F | RG | P | Service | Événement |
|------|----------|--------|---|----|---|---------|-----------|
| A01–A03 | Créer l'employé | Chargé RH | F03 | RG04–RG07 | P01, P23 | `create_employee` | hr.employee_created |
| A04 | Créer le contrat | Chargé RH | F06 | RG10, RG11, RG13 | P21, P22, P27 | `create_contract` | — |
| A06 | Signer | Responsable RH | F06 | RG25 | P12 | `sign_contract` | hr.contract_signed |
| A07 | Activer | Système | F06 | RG12 | — | `activate_contract` | hr.employee_hired |
| A09 | Check-list | Système | F10 | — | P09 | `start_checklist` | — |
| A10–A13 | Avenant | RH | F07 | RG15, SoD1 | P10 | `create/approve/sign/apply_amendment` | hr.amendment_applied |
| A20–A24 | Mouvement | RH | F11 | RG16–RG18 | P11 | `create/approve/apply_movement` | hr.movement_applied |
| A30–A36 | Sortie | RH | F14 | RG21–RG23, SoD2 | P13 | `start/notify/approve/confirm_exit` | hr.employee_left |
