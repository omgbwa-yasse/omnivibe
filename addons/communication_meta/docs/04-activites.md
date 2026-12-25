# communication_meta — Activités

```mermaid
flowchart TD
  subgraph Meta
    M1[Message du client] --> M2[POST signé au webhook du compte]
  end
  subgraph Omni
    M2 --> D1{Signature valide ?}
    D1 -- Non --> R1[403, rien n'est créé]
    D1 -- Oui --> D2{Message ou accusé ?}
    D2 -- Message --> A1[Pièce : ⚙ P03 copie ou lien] --> A2[communication.receive]
    D2 -- Accusé --> A3[État envoyé → remis → lu / échec]
    A3 --> E1((⚡ communication_meta.message.status))
  end
  subgraph Agent
    A2 --> B1[Ouvre la conversation]
    B1 --> D3{Fenêtre ⚙ P01 ouverte ?}
    D3 -- Oui --> B2[Réponse libre] --> S1[API Graph, ⚙ P02 accusé de lecture]
    D3 -- Non, WhatsApp --> B3[Choisit un modèle approuvé] --> S1
    D3 -- Non, Messenger moins de 7 jours --> B4[Réponse avec HUMAN_AGENT] --> S1
    D3 -- Non, plus de 7 jours --> R2[Refus]
  end
```
