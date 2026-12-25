# 66 Microfinance — Diagrammes d'activités

## A1 — Adhésion d'un sociétaire

```mermaid
flowchart TD
  subgraph Agent de crédit
    A01[Créer la fiche : contact, agence, secteur] --> A02[Vigilance clientèle dans le pack LBC/FT]
  end
  subgraph Caissier
    A02 --> A03[Encaisser les parts ⚙ P11 P12]
  end
  subgraph Chef d'agence
    A03 --> D1{Listes, vigilance ⚙ P23, parts ?}
    D1 -- Non --> X1[Refus RG19 : compléter ou renvoyer à la conformité]
    D1 -- Oui --> D2{Groupe solidaire ?}
    D2 -- Oui --> D3{≥ ⚙ P22 membres ?}
    D3 -- Non --> X2[Refus RG34]
    D3 -- Oui --> A04[Admettre]
    D2 -- Non --> A04
  end
  A04 --> E1((⚡ microfinance.member.admitted))
```

## A2 — Journée de caisse

```mermaid
flowchart TD
  subgraph Caissier
    B01[Ouvrir la journée : guichet, encaisse] --> B02[Opérations espèces : dépôts, retraits, décaissements, remboursements, parts]
    B02 --> B03{Encaisse insuffisante ?}
    B03 -- Oui --> B04[Demander un approvisionnement : transfert depuis le coffre]
    B04 --> B02
    B03 -- Non --> B05[Compter et arrêter]
    B05 --> D1{Écart > ⚙ P17 ?}
    D1 -- Oui --> B06[Saisir le motif RG16]
    D1 -- Non --> B07[Journée close]
    B06 --> B07
  end
  subgraph Chef caissier
    B07 --> B08[Valider : personne ≠ caissier]
  end
  B07 --> E1((⚡ microfinance.cash.closed))
  B08 --> E2((⚡ microfinance.cash.validated))
```

## A3 — Cycle du crédit

```mermaid
flowchart TD
  subgraph Agent de crédit
    C01[Saisir la demande RG07 RG34] --> C02[Visite et analyse de capacité RG22]
    C02 --> C03[Garanties : décote RG26, caution RG27]
    C03 --> C04{Soumettre : capacité ⚙ P18, garanties, ⚙ P06, ⚙ P15}
    C04 -- Refus --> C02
  end
  C04 -- OK --> E1((⚡ loan.submitted))
  E1 --> D1{Montant > ⚙ P19 ou dirigeant ?}
  subgraph Chef d'agence
    D1 -- Non --> C05[Approuver RG12]
  end
  subgraph Comité de crédit
    D1 -- Oui --> C06[Décision en séance RG35]
    C06 -- Ajourné --> C06
    C06 -- Rejeté --> C07[Rejet motivé, garanties levées]
    C06 -- Accordé --> C05
  end
  C05 --> D2{Épargne obligatoire RG09, revenu ⚙ P04, TEG ≤ usure ?}
  D2 -- Non --> X1[Refus]
  D2 -- Oui --> E2((⚡ loan.approved))
  subgraph Caissier
    E2 --> C08[Décaisser le net RG37 : caisse ou compte]
  end
  C08 --> E3((⚡ loan.disbursed))
  E3 --> C09[Remboursements RG14 / ordres permanents RG32]
  C09 --> D3{Soldé ?}
  D3 -- Oui --> E4((⚡ loan.closed : nantissements levés))
  D3 -- Retard --> C10[Recouvrement : actions, promesses]
  C10 --> D4{Retard}
  D4 -- Difficulté passagère --> C11[Restructurer ⚙ P20 ⚙ P21]
  D4 -- ≥ ⚙ P26 jours --> C12[Réaliser les garanties]
  D4 -- ≥ ⚙ P10 jours --> C13[Passer en perte]
  C11 --> C09
  C12 --> C09
  C13 --> C14[Récupérations]
```

## A4 — Arrêté mensuel

```mermaid
flowchart TD
  subgraph Comptable
    D01[Créer l'arrêté à la date de fin de mois] --> D02[Calculer : classe, provision par crédit, PAR]
    D02 --> D03{Contrôle des chiffres}
    D03 -- À reprendre --> D02
    D03 -- OK --> D04[Valider RG30]
  end
  D04 --> E1((⚡ provisions.validated))
  E1 --> D05[Écriture de dotation ou de reprise RG31]
```

## A5 — Traitement de nuit (`microfinance_daily`, 01:30)

Dormance (RG21) → renouvellement des DAT (RG33) → ordres permanents (RG32) → promesses tenues ou non → événements de retard à 1, 30 et 90 jours. Le 1er du mois à 02:00, `microfinance_accrue` verse intérêts et frais (F07).

## Tableau des activités

| Code | Activité | Acteur | F | Règles | Paramètres | Événement | Service |
|------|----------|--------|---|--------|-----------|-----------|---------|
| A01 | Créer un sociétaire | Agent | F01 | — | P01 | — | `validate_member` |
| A03 | Encaisser les parts | Caissier | F02 | RG15 | P12 | — | `subscribe_shares` |
| A04 | Admettre | Chef d'agence | F03 | RG19, RG34 | P11, P22, P23 | member.admitted | `guard_admit` |
| A05 | Sortir | Chef d'agence | F03 | RG20 | — | member.left | `guard_leave` |
| B01 | Ouvrir une journée | Caissier | F08 | RG15 | — | — | `validate_session` |
| B02 | Dépôt / retrait | Caissier | F06 | RG02–RG05, RG15, RG21 | P16 | savings.posted | `post_savings` |
| B04 | Transfert de caisse | Caissier | F08 | RG17 | — | — | `validate_transfer`, `guard_receive_transfer` |
| B05 | Arrêter | Caissier | F08 | RG16 | P17 | cash.closed | `guard_close_session` |
| B08 | Valider | Chef caissier | F08 | RG16 | — | cash.validated | `guard_validate_session` |
| C01 | Saisir la demande | Agent | F09 | RG07, RG18, RG34, RG36 | — | — | `validate_loan` |
| C02 | Analyser | Agent | F09 | RG22 | P14 | — | `validate_analysis` |
| C03 | Garanties | Agent | F09 | RG26, RG27 | — | — | `validate_guarantee` |
| C04 | Soumettre | Agent | F09 | RG10, RG22, RG25, RG26 | P06, P15, P18 | loan.submitted | `guard_submit` |
| C05 | Approuver | Chef d'agence / comité | F10 | RG09, RG11–RG13, RG23, RG24 | P04, P07, P19 | loan.approved | `guard_approve` |
| C06 | Décision du comité | Comité | F10 | RG35 | P25 | — | `decide` |
| C08 | Décaisser | Caissier | F11 | RG05, RG18, RG37 | — | loan.disbursed | `guard_disburse` |
| C09 | Rembourser | Caissier | F12 | RG14, RG29 | P08, P09 | loan.repaid | `repay`, `reverse_repayment` |
| C11 | Restructurer | Comité | F14 | RG28 | P20, P21 | loan.rescheduled | `reschedule` |
| C12 | Réaliser une garantie | Agent | F15 | RG26 | P26 | guarantee.realized | `guard_realize` |
| C13 | Passer en perte | Comité | F16 | RG13 | P10 | loan.written_off | `guard_write_off` |
| D02 | Calculer l'arrêté | Comptable | F17 | — | — | — | `compute_provisions` |
| D04 | Valider l'arrêté | Comptable | F17 | RG30, RG31 | — | provisions.validated | `guard_validate_provisions` |
