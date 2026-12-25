# 136 Archives historiques — Diagrammes d'activités

## Versement (F05, F06)

```mermaid
flowchart TD
  subgraph Service versant
    A01[Proposer un bordereau : lignes boîtes et fichiers] --> A01b{Depuis le module 14 ?}
    A01b -- Oui, add-on --> A02[Choisir les documents conservés ; empreintes reprises de 14]
    A01b -- Non --> A03[Saisir les lignes]
  end
  subgraph Archiviste
    A02 --> A04[Recevoir]
    A03 --> A04
    A04 --> D1{Au moins une ligne ?}
    D1 -- Non --> X1[Refus RG09]
    D1 -- Oui --> E1((⚡ transfer.received))
    E1 --> A05[Contrôler : copie des fichiers, SHA-256 recalculé, boîtes cochées]
    A05 --> E2((⚡ transfer.checked))
  end
  subgraph Directeur
    E2 --> D2{Lignes manquantes ou altérées ?}
    D2 -- Oui --> D3{⚙ P14 accepter malgré tout ?}
    D3 -- Non --> A06[Refuser avec motif] --> E3((⚡ transfer.refused))
    D3 -- Oui --> A07[Accepter]
    D2 -- Non --> A07
    A07 --> A08[Choisir l'unité parente et intégrer]
    A08 --> D4{Unité parente ?}
    D4 -- Non --> X2[Refus RG12]
    D4 -- Oui --> A09[Créer unités ⚙ P12, supports ⚙ P15, fichiers, entrée] --> E4((⚡ transfer.integrated))
  end
  E3 --> A10[Add-on : documents de nouveau candidats]
  E4 --> A11[Add-on : documents marqués versés]
```

## Support porteur de données (F10, F11, F14, F15)

```mermaid
flowchart TD
  subgraph Archiviste
    B01[Enregistrer le support : type, année, contenant] --> D1{Type contient des données ?}
    D1 -- Non --> B02[Extraction sans objet]
  end
  subgraph Archiviste numérique
    D1 -- Oui --> B03[À extraire]
    B03 --> D2{Lecteur disponible ?}
    D2 -- Non --> R1[Support à risque : no_reader] --> B04[Planifier une migration / prestataire]
    D2 -- Oui --> B05[Lire le support, déposer l'image ou les fichiers]
    B05 --> D3{Lecture réussie ?}
    D3 -- Oui --> B06[Extrait] --> E1((⚡ carrier.extracted))
    D3 -- Non --> D4{Dernier essai ?}
    D4 -- Non --> B07[Échec, à refaire] --> B05
    D4 -- Oui --> B08[Illisible : support à risque]
    B04 --> B09[Migration réalisée : fichier dérivé] --> B06
  end
```

## Contrôle d'intégrité (F13, tâche quotidienne)

```mermaid
flowchart TD
  C01[Chaque nuit] --> C02[Fichiers non contrôlés depuis ⚙ P20 jours, 500 max]
  C02 --> C03[Relire le fichier et recalculer le SHA-256]
  C03 --> D1{Identique ?}
  D1 -- Oui --> C04[Contrôle conforme]
  D1 -- Non ou illisible --> C05[Contrôle négatif] --> E1((⚡ fixity.failed)) --> C06[Restaurer depuis une autre copie]
```

## Communication en salle de lecture (F19)

```mermaid
flowchart TD
  subgraph Lecteur
    L01[Demander une unité, éventuellement un support précis]
  end
  subgraph Agent de salle
    L01 --> D1{Carte active, valide, règlement accepté, limite du jour ?}
    D1 -- Non --> X1[Refus RG22]
    D1 -- Oui --> D2{Unité communicable ?}
    D2 -- Non --> D3{Dérogation + référence + droit ?}
    D3 -- Non --> X2[Refus RG23]
    D3 -- Oui --> D4
    D2 -- Oui --> D4{Support en état critique ?}
    D4 -- Oui, ⚙ P24 --> D5{Copie numérique ?}
    D5 -- Non --> X3[Refus : numériser d'abord]
    D5 -- Oui --> L02[Approuver : copie seulement]
    D4 -- Non --> L03[Approuver]
    L02 --> L04[Communiquer : retour attendu ⚙ P23]
    L03 --> L04 --> E1((⚡ reading.delivered))
    E1 --> L05[Retour : support remis en place] --> E2((⚡ reading.returned))
  end
```

## Entrée par don ou dépôt (F04) et élimination (F23)

```mermaid
flowchart TD
  F01[Créer l'entrée : mode, provenance, importance] --> D0{Dépôt ?}
  D0 -- Oui --> F02[Date de fin du dépôt obligatoire RG07]
  D0 -- Non --> F03
  F02 --> F03[Recevoir] --> F04[Décrire les unités]
  F04 --> D1{⚙ P13 acte signé ?}
  D1 -- Non --> X1[Refus RG08]
  D1 -- Oui --> F05[Traiter] --> E1((⚡ accession.processed))
  F05 --> F06[Proposer un tri] --> D2{⚙ P19 visa ?}
  D2 -- Non --> X2[Refus RG26]
  D2 -- Oui --> F07[Approuver] --> F08[Détruire] --> E2((⚡ weeding.done))
```

## Tableau des activités

| Code | Activité | Acteur | Fonctionnalité | Règles | Paramètres | Service | Événement |
|------|----------|--------|----------------|--------|------------|---------|-----------|
| A01 | Proposer un bordereau | Service versant | F05, F06 | RG09 | P02 | `new_slip`, `add_slip_line`, add-on `propose` | — |
| A04 | Recevoir | Archiviste | F05 | RG09 | — | `guard_receive_slip` | transfer.received |
| A05 | Contrôler | Archiviste | F05 | RG10 | — | `effect_check_slip`, fetcher | transfer.checked |
| A07 | Accepter | Directeur | F05 | RG11 | P14 | `guard_accept_slip` | transfer.accepted |
| A09 | Intégrer | Directeur | F05 | RG12 | P12, P15 | `effect_integrate_slip` | transfer.integrated |
| B01 | Enregistrer un support | Archiviste | F10 | RG15 | — | `validate_carrier` | — |
| B05 | Extraire | Archiviste numérique | F11 | RG17 | P18 | `add_digital_object` | carrier.extracted |
| B07 | Constater l'échec | Archiviste numérique | F11 | RG15 | — | `extraction_failed` | — |
| B09 | Migrer | Archiviste numérique | F14 | RG19 | — | `guard_complete_preservation` | preservation.done |
| C03 | Contrôler l'intégrité | Tâche | F13 | RG18 | P20 | `verify_fixity`, `daily` | fixity.failed |
| L03 | Approuver une communication | Agent de salle | F19 | RG22, RG23 | P24 | `guard_approve_request` | — |
| L04 | Communiquer | Agent de salle | F19 | — | P23 | `effect_deliver` | reading.delivered |
| L05 | Réintégrer | Agent de salle | F19 | — | — | `effect_return` | reading.returned |
| F05 | Traiter une entrée | Archiviste | F04 | RG07, RG08 | P13 | `guard_process_accession` | accession.processed |
| F07 | Viser une élimination | Directeur | F23 | RG26 | P19 | `guard_approve_weeding` | — |
