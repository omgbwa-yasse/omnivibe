# 32 Paie — Étape 4 : diagrammes d'activités

## Processus mensuel

```mermaid
flowchart TD
  subgraph Gestionnaire paie
    A01[Ouvrir le mois ⚙ P03] --> A02[Saisir ou importer les variables ⚙ simulation]
    A02 --> A03[Calculer]
  end
  subgraph Système
    A03 --> D0{⚙ P07 présences clôturées ?}
    D0 -- Non --> X0[Refus RG07]
    D0 -- Oui --> A04[Reprendre heures sup., absences 33 et nuits, astreintes 78 ⚙ P06]
    A04 --> A05[Calculer chaque bulletin : prorata ⚙ P04, rubriques ordonnées, assiettes, cotisations, impôts, arrondis ⚙ P14]
    A05 --> A06[Contrôles A01–A08 ⚙ P05, P13]
    A06 --> E1((⚡ payroll.calculated, N02))
  end
  subgraph Gestionnaire paie
    E1 --> D1{Anomalies ?}
    D1 -- Bloquante --> A07[Corriger à la source puis recalculer] --> A03
    D1 -- Non bloquante --> A08[Acquitter avec commentaire]
  end
  subgraph Responsable paie
    A08 --> D2{SoD1 : a-t-il lancé le calcul ?}
    D1 -- Aucune --> D2
    D2 -- Oui --> X1[Refus]
    D2 -- Non --> A09[Valider]
    A09 --> E2((⚡ payroll.validated))
    E2 --> A10[Clôturer : numéros sans trou, empreinte, DIPE figée]
    A10 --> E3((⚡ payroll.closed, N03))
    E3 --> D3{⚙ P11 diffusion auto ?}
    D3 -- Oui --> A11[Diffuser, N04]
    D3 -- Non --> A11b[Diffuser plus tard]
  end
  subgraph Add-ons
    E3 --> X2[Écritures comptables, virements]
  end
```

## Rappel et sortie

```mermaid
flowchart TD
  R1[Erreur découverte sur un mois clos] --> R2[Saisir la correction et le motif]
  R2 --> R3[Recalcul du mois clos avec ses règles datées]
  R3 --> R4[Différences des gains et retenues reportées sur le mois ouvert]
  R4 --> R5[Cotisations et impôts recalculés au calcul du mois ouvert]
  H1((hr.exit_confirmed)) --> H2[Congés restants repris en jours ICP] --> H3[N06 : préavis et indemnité à saisir]
  H3 --> H4[Bulletin « solde de tout compte » au calcul]
```

| Code | Activité | Acteur | F | Règles | Paramètres | Service | Événement |
|------|----------|--------|---|--------|------------|---------|-----------|
| A01 | Ouvrir le mois | Gestionnaire | F09 | RG08 | P03 | `period.open_period` | — |
| A02 | Saisir, importer | Gestionnaire | F07 | RG13 | — | `variables.add_variable`, `import_variables` | — |
| A03–A06 | Calculer et contrôler | Gestionnaire, système | F08, F10, F12 | RG06, RG07, RG09, RG10, RG14 | P04–P07, P13, P14 | `period.calculate`, `engine.compute` | `payroll.calculated` |
| A08 | Acquitter | Gestionnaire | F12 | — | — | `period.acknowledge` | — |
| A09 | Valider | Responsable | F13 | RG11, RG14 | — | `period.validate` | `payroll.validated` |
| A10 | Clôturer | Responsable | F13, F18 | RG12, RG13 | P02 | `period.close`, `declarations.build_all` | `payroll.closed` |
| A11 | Diffuser | Responsable | F16 | — | P11 | `period.distribute` | `payroll.alert` (N04) |
| R2–R4 | Rappel | Gestionnaire | F14 | RG13 | — | `recall.create_recall` | — |
| H2 | Solde de tout compte | Système | F15 | — | — | `handlers.on_exit` | `payroll.alert` (N06) |
| S1 | Rappel d'échéance | Système | F18 | — | P09 | `scheduled.run_daily` | `payroll.alert` (N05) |
