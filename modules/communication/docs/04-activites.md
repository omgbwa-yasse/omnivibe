# 73 Communication — Activités

```mermaid
flowchart TD
  subgraph Client
    A01[Écrit par courriel, WhatsApp, Messenger, chat]
  end
  subgraph Omni
    A01 --> A02[Webhook du canal]
    A02 --> D1{Conversation ouverte ou résolue depuis moins de ⚙ P03 jours ?}
    D1 -- Oui --> A03[Ajout au fil, non lus +1]
    D1 -- Non --> A04[Nouvelle conversation ⚙ P01]
    A04 --> D2{Expéditeur connu ?}
    D2 -- Non, canal auto_lead --> A05[Piste CRM créée]
    D2 -- Oui --> A06[Lien au contact]
    A05 --> A07[Agent le moins chargé, échéance ⚙ P02]
    A06 --> A07
  end
  subgraph Agent
    A07 --> A08[Répond, réponse type ou note]
    A08 --> D3{Courriel ?}
    D3 -- Oui --> A09[Envoyé]
    D3 -- Non --> A10[À envoyer à la main]
    A09 --> A11[Résout, satisfaction]
    A10 --> A11
  end
  A11 --> E1((⚡ communication.conversation.resolved))
  A11 --> A12[Close après ⚙ P04 jours]
```

```mermaid
flowchart TD
  subgraph Chargé de communication
    B01[Rédige le communiqué] --> B02[Soumet]
  end
  subgraph Direction
    B02 --> D1{Valide ? ⚙ P05}
    D1 -- Non --> B01
    D1 -- Oui --> B03[Validé]
  end
  B03 --> D2{Embargo passé ?}
  D2 -- Non --> B04[Attente]
  D2 -- Oui --> B05[Diffusion à la liste presse]
  B05 --> E2((⚡ communication.press.published))
  B05 --> B06[Saisie des retombées]
```

| Code | Activité | Service |
|------|----------|---------|
| A02–A07 | Réception | `services.receive` |
| A08 | Réponse, note | `services.reply`, `services.add_note` |
| A11 | Résolution | `conversation_flow` « resolve » |
| A12 | Clôture automatique | `services.sweep` |
| B02–B05 | Communiqué | `press_flow` |
