# 128 SST — Étape 4 : activités

```mermaid
flowchart TD
  subgraph Salarié
    A04[Déclarer l'incident] --> E1((⚡ ohs.incident_reported))
  end
  subgraph Responsable HSE
    E1 --> D0{Déclarable ? ⚙ P04}
    D0 -- Oui --> A05[Saisir victime et arrêt]
    A05 --> A08[Déclarer à l'organisme] --> E2((⚡ ohs.accident_declared))
    D0 -- Non --> A06
    A05 --> A06[Ouvrir l'enquête]
    A06 --> A07[Arbre des causes, conclusions]
    A07 --> A09[Actions correctives → tâches]
    A09 --> D1{Actions terminées ?}
    D1 -- Oui --> A10[Clore] --> E3((⚡ ohs.incident_closed))
    A06 --> A11[Classer sans suite]
  end
```

```mermaid
flowchart TD
  subgraph Demandeur
    A17[Demander un permis ⚙ P10]
  end
  subgraph Chef de site
    A17 --> D1{Précautions cochées et habilitations ? ⚙ P11}
    D1 -- Oui --> A18[Approuver] --> E1((⚡ ohs.permit_approved))
    D1 -- Non --> A18b[Refuser]
  end
  E1 --> A19[Clore en fin de travaux] --> E2((⚡ ohs.permit_closed))
  E1 --> X[Expiration automatique]
```

| Code | Activité | Acteur | Service |
|---|---|---|---|
| A01 | Évaluer un risque | HSE | `risks.save_hazard` |
| A04 | Déclarer un incident | Salarié | `incidents.report_incident` |
| A05 | Victime | HSE / déclarant | `incidents.add_victim` |
| A06 | Ouvrir l'enquête | HSE | `incidents.start_investigation` |
| A07 | Arbre des causes | HSE | `incidents.save_investigation` |
| A08 | Déclarer | HSE | `incidents.declare` |
| A09 | Action | HSE | `actions.add_action` |
| A10 | Clore | HSE | `incidents.close_incident` |
| A11 | Classer | HSE | `incidents.dismiss_incident` |
| A12–A14 | EPI | HSE / salarié | `ppe.*` |
| A15–A16 | Inspection | HSE | `inspections.*` |
| A17–A19 | Permis | Demandeur / chef de site | `permits.*` |
