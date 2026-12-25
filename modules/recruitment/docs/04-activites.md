# 34 Recrutement — Étape 4 : diagrammes d'activités

## Processus 1 — De la demande à l'offre

```mermaid
flowchart TD
  subgraph Manager
    A01[Rédiger la demande : emploi, unité, postes, motif, salaire indicatif] --> A02[Soumettre]
  end
  subgraph Chargé de recrutement
    A02 --> D1{Valider ?}
    D1 -- Non --> A03[Refuser avec motif] --> E0((⚡ N01))
    D1 -- Oui --> D2{Hors plan ou salaire > ⚙ P02 ?}
  end
  subgraph Direction
    D2 -- Oui --> D3{Approuver ? SoD : pas le valideur}
    D3 -- Non --> A03
  end
  D2 -- Non --> A04[Demande approuvée]
  D3 -- Oui --> A04
  A04 --> A05[Créer l'offre : pipeline copié, grille, jury]
  A05 --> A06[Publier ; interne si coché] --> E1((⚡ recruitment.opening_published))
```

## Processus 2 — Candidature et sélection

```mermaid
flowchart TD
  subgraph Chargé / salarié / coopteur
    A10[Saisir ou importer la candidature] --> D10{Candidat connu ? email, téléphone}
    D10 -- Oui --> A11[Rattacher à la fiche existante]
    D10 -- Non --> A12[Créer la fiche + consentement]
    A11 --> A13[Candidature à la 1re étape]
    A12 --> A13
  end
  subgraph Chargé
    A13 --> A14[Déplacer dans le pipeline ⚡ application_moved]
    A14 --> D11{Étape entretien et candidat interne ? ⚙ P07}
    D11 -- Oui --> N1((N03 manager))
    A14 --> A15[Planifier un entretien, jury] --> N2((N04))
    A14 --> A16[Refuser : motif + message ⚙ P10]
  end
  subgraph Jury
    A15 --> A17[Évaluer : notes pondérées, recommandation ; avis des autres masqués ⚙ P05]
  end
```

## Processus 3 — Proposition et embauche

```mermaid
flowchart TD
  subgraph Chargé
    A20[Rédiger la proposition : salaire, date, contrat, essai] --> D20{Salaire > indicatif ?}
    D20 -- Non --> A22[Envoyer : candidature à l'étape offre]
  end
  subgraph Approbateur
    D20 -- Oui --> D21{Approuver ? pas le rédacteur}
    D21 -- Non --> A21[Retour en brouillon]
    D21 -- Oui --> A22
  end
  subgraph Candidat
    A22 --> D22{Réponse}
    D22 -- Refus --> A23[Refusée ; candidature clôturée]
    D22 -- Accord --> A24[Acceptée]
  end
  subgraph Chargé
    A24 --> A25[Embaucher : données légales saisies maintenant]
    A25 --> A26[hr.interface.hire_candidate : salarié brouillon + contrat brouillon]
    A26 --> E3((⚡ recruitment.hired, N07))
    A26 --> D23{Embauches = postes ?}
    D23 -- Oui --> A27[Offre pourvue]
  end
```

## Processus 4 — Tâche quotidienne

`run_daily` : propositions échues → `expired` ; candidatures sans mouvement depuis P09 → alerte au chargé ; candidats inactifs depuis P04 mois → anonymisés (RG05).

## Activités

| Code | Activité | Acteur | F | Règles | Paramètres | Service | Événement |
|------|----------|--------|---|--------|------------|---------|-----------|
| A01–A04 | Demande | Manager, chargé, direction | F01 | RG01, RG02 | P02 | `requisitions.*` | `requisition_decided` |
| A05–A06 | Offre | Chargé | F02, F03 | RG03 | P01b, P03 | `openings.*` | `opening_published` |
| A10–A13 | Candidature | Chargé, salarié | F05, F07 | RG04, RG06, RG14 | P08 | `candidates.*`, `applications.apply` | — |
| A14, A16 | Pipeline, refus | Chargé | F08, F09 | RG07, RG08 | P07, P10 | `applications.move/close` | `application_moved` |
| A15, A17 | Entretien, évaluation | Chargé, jury | F11–F13 | RG09 | P05 | `interviews.*`, `evaluations.*` | — |
| A20–A24 | Proposition | Chargé, approbateur | F14 | RG11 | P13 | `offers.*` | — |
| A25–A27 | Embauche | Chargé | F15 | RG10, RG12 | — | `offers.hire` | `hired` |
| A30 | Tâche quotidienne | Système | F06 | RG05 | P04, P09 | `scheduled.run_daily` | — |
