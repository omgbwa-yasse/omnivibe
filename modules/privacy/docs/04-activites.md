# 125 Protection des données personnelles — Activités

## Demande d'une personne
```mermaid
flowchart TD
  subgraph DPO
    A01[Enregistrer la demande] --> E1((échéance = réception + ⚙ P03))
    A01 --> A02[Confier à une personne chargée]
    A02 --> E2((⚡ request_assigned))
  end
  subgraph Personne chargée
    E2 --> A03[Vérifier l'identité]
    A03 --> A04[Rechercher les données dans les modules]
    A04 --> D1{Complexe ?}
    D1 -- Oui --> A05[Prolonger ≤ ⚙ P04, motif]
    D1 -- Non --> D2{Recevable ?}
    A05 --> D2
    D2 -- Oui --> A06[Répondre]
    D2 -- Non --> A07[Refuser avec motif]
  end
  A06 --> A08[Clore]
  A07 --> A08
  A08 -. après ⚙ P09 mois .-> A09[Effacer l'identité du demandeur]
```

## Violation de données
```mermaid
flowchart TD
  subgraph Salarié
    B01[Signaler la violation] --> E3((⚡ breach_declared))
  end
  subgraph DPO
    E3 --> B02[Évaluer : nature, données, personnes, risque]
    B02 --> D1{Risque ?}
    D1 -- Aucun --> B05[Documenter et clore]
    D1 -- Risque --> B03[Notifier l'autorité avant découverte + ⚙ P05 h]
    D1 -- Élevé --> B03
    B03 --> D2{Élevé ?}
    D2 -- Oui --> B04[Informer les personnes ou motiver l'exemption]
    D2 -- Non --> B05
    B04 --> B05
  end
```

## Registre et AIPD
```mermaid
flowchart TD
  C01[Décrire le traitement] --> D1{Données sensibles ou AIPD requise ?}
  D1 -- Non --> C04[Activer]
  D1 -- Oui --> C02[Rédiger l'AIPD]
  C02 --> C03[Soumettre]
  C03 --> D2{Validation par un autre DPO}
  D2 -- Renvoyée --> C02
  D2 -- Validée --> C04
  C04 --> C05[Revue tous les ⚙ P06 mois]
  C05 --> C04
  C04 --> C06[Retirer]
```

| Code | Activité | Service | Événement |
|------|----------|---------|-----------|
| A01 | Enregistrer une demande | `requests.create_request` | `request_received` |
| A02 | Confier | `requests.assign_request` | `request_assigned` |
| A03 | Vérifier l'identité | `requests.verify_identity` | — |
| A04 | Rechercher les données | `discovery.find` | — |
| A05 | Prolonger | `requests.extend_request` | — |
| A06 | Répondre | `requests.answer_request` | `request_answered` |
| A07 | Refuser | `requests.reject_request` | `request_answered` |
| A08 | Clore | `requests.close_request` | — |
| A09 | Effacer l'identité | `requests.purge` | — |
| B01 | Signaler | `breaches.declare_breach` | `breach_declared` |
| B02 | Évaluer | `breaches.assess_breach` | — |
| B03 | Notifier l'autorité | `breaches.notify_authority` | — |
| B04 | Informer les personnes | `breaches.notify_subjects` | — |
| B05 | Clore | `breaches.close_breach` | `breach_closed` |
| C01–C06 | Registre et AIPD | `registry.*` | `dpia_submitted`, `review_due` |
