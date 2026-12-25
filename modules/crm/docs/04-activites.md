# 142 CRM — Diagrammes d'activités

## Piste : de l'arrivée à la conversion

```mermaid
flowchart TD
  subgraph Visiteur ou module 24 / 73
    A01[Envoyer le formulaire ou appeler create_lead]
  end
  subgraph Système
    A01 --> D0{⚙ P14 RG19 piège, site, limite IP}
    D0 -- refusé --> X1[Envoi conservé avec motif]
    D0 -- accepté --> A02[Numéroter ⚙ P01]
    A02 --> A03[Compte par domaine ⚙ P11 P12]
    A03 --> A04[Noter ⚙ P04 P05]
    A04 --> D1{Doublon RG05 ?}
    D1 -- oui --> A05[Paire à vérifier]
    D1 -- non --> A06
    A05 --> A06{⚙ P03 attribution auto ?}
    A06 -- oui --> A07[Équipe : ville, pays, ⚙ P06 ; commercial tour à tour]
    A07 --> E1((⚡ crm.lead.created))
    A06 -- non --> E1
  end
  subgraph Commercial
    E1 --> A08[Appeler : activité réalisée]
    A08 --> A09{Besoin confirmé ?}
    A09 -- non --> A10[Écarter avec motif ⚡ crm.lead.disqualified]
    A09 -- oui --> A11[Qualifier ⚡ crm.lead.qualified]
    A11 --> D2{Doublon signalé ?}
    D2 -- oui --> A12[Fusionner ou confirmer]
    D2 -- non --> A13[Convertir : compte, personne, opportunité ⚡ crm.lead.converted]
    A12 --> A13
  end
```

## Opportunité : du pipeline à la clôture

```mermaid
flowchart TD
  subgraph Commercial
    B01[Opportunité à la première étape] --> B02[Glisser vers l'étape suivante]
    B02 --> D1{RG12 champs requis remplis ?}
    D1 -- non --> B03[Refus : champs listés]
    D1 -- oui --> B04[Probabilité de l'étape, pondéré, StageChange ⚡ stage_changed]
    B04 --> B05{Issue}
    B05 -- gagnée --> B06[Gagner ⚡ crm.opportunity.won]
    B06 --> D2{⚙ P09 devis auto ?}
    D2 -- oui --> B07[Devis brouillon module 17]
    B05 -- perdue --> B08[Perdre : motif ⚙ P08 ⚡ crm.opportunity.lost]
  end
  subgraph Tâche quotidienne crm_daily
    C01[Affaires sans changement d'étape] --> D3{> délai étape / pipeline / ⚙ P07 ?}
    D3 -- oui --> C02[Marquer bloquée ⚡ crm.opportunity.stalled]
    C03[Objectifs du mois recalculés]
  end
  subgraph Responsable
    B06 --> B09[Rouvrir si erreur ⚡ crm.opportunity.reopened]
    B08 --> B09
  end
```

## Séquence de relance

```mermaid
flowchart TD
  S01[Inscrire la piste ou l'affaire RG18] --> S02[Étape 1 : activité créée à J+délai]
  S02 --> S03[Commercial réalise l'activité]
  S03 --> D1{Le prospect a répondu et arrêt prévu ?}
  D1 -- oui --> S05[Séquence terminée]
  D1 -- non --> D2{Étape suivante ?}
  D2 -- oui --> S02
  D2 -- non --> S05
  S05 --> E((⚡ crm.sequence.finished))
```

| Code | Activité | Acteur | Fonctionnalité | Règles | Service |
|------|----------|--------|----------------|--------|---------|
| A01 | Recevoir une piste | Visiteur, modules | F01, F16 | RG02, RG19 | `create_lead`, `submit_form` |
| A03 | Rattacher au compte | Système | F11 | RG08 | `account_for_email` |
| A04 | Noter | Système | F02 | RG03 | `score_lead` |
| A05 | Signaler un doublon | Système | F03 | RG05 | `find_duplicate` |
| A07 | Attribuer | Système | F04 | RG04 | `assign`, `next_salesperson` |
| A12 | Fusionner | Responsable | F03 | RG06 | `merge_leads`, `merge_candidate` |
| A13 | Convertir | Commercial | F05 | RG07 | `effect_convert` |
| B02 | Changer d'étape | Commercial | F07 | RG09–RG12 | `move_stage` |
| B06 | Gagner | Commercial | F09 | RG14 | `effect_win` |
| B07 | Créer le devis | Système, commercial | F10 | RG14 | `build_quote`, `make_quote` |
| B08 | Perdre | Commercial | F09 | RG13 | `guard_lose`, `effect_lose` |
| B09 | Rouvrir | Responsable | F09 | RG15 | `effect_reopen` |
| C02 | Repérer les affaires bloquées | Tâche | F12 | RG20 | `mark_stalled` |
| S02 | Planifier une étape | Système | F15 | RG18 | `enroll`, `advance` |
