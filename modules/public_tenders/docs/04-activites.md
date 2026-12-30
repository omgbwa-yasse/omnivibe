# Activités — Marchés publics

```mermaid
flowchart TD
  subgraph Rédaction
    A01[Saisir ou importer l'avis] --> A02[Répondre à cet avis]
    A02 --> A03[Noter la grille]
    A05[Préparer les pièces et les prix]
  end
  subgraph Décision
    A03 --> D1{Go ? ⚙ P05 P06}
    D1 -- Non --> F1[Avis écarté ⚡ bid.no_go]
    D1 -- Oui --> A04[Pièces créées ⚡ bid.go]
  end
  A04 --> A05
  subgraph Responsable
    A05 --> A06[Contrôler les pièces ⚙ P07]
    A06 --> D2{Dossier complet ? RG07}
    D2 -- Non --> A05
    D2 -- Oui --> A07[Prêt, dossier .zip]
    A07 --> A08[Déposer avec récépissé ⚙ P08 ⚡ bid.submitted]
    A08 --> D3{Résultat}
    D3 -- Perdu --> A09[Motif, caution à récupérer ⚡ bid.lost]
    A09 --> A10[Recours avant le dernier jour ⚙ P12]
    D3 -- Gagné --> A11[Marché ouvert ⚡ bid.won]
  end
```

```mermaid
flowchart TD
  subgraph Suivi des marchés
    B01[Marché attribué] --> B02[Caution définitive]
    B02 --> B03[Ordre de démarrage]
    B03 --> B04[Décomptes, avenants, suspensions]
    B04 --> B05[Réception provisoire]
    B05 --> D4{Réserves levées et garantie finie ?}
    D4 -- Non --> B06[Lever les réserves] --> D4
    D4 -- Oui --> B07[Réception définitive : retenue et cautions à récupérer]
  end
```
