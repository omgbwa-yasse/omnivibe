# 99 — Activités

```mermaid
flowchart TD
  A[Constitution : membres, mains, avalistes, bureau] --> B[Droits d'entrée] --> C[Démarrer : calendrier]
  C --> S[Séance] --> P[Présences] --> K[Cotisations, amendes] --> E{Enchères ?}
  E --> CL{Clôture : quorum, cotisations complètes ?}
  CL -- manquantes, P03 --> D[Dettes + amende d'absence]
  CL --> BEN[Bénéficiaire : rang, tirage, enchère] --> AV{Avaliste ?} --> LOT[Lot net des dettes] --> V[Versement]
  V --> S
  S -. dernière séance .-> F[Bilan, partage de la caisse] --> R[Nouveau cycle]
```

Caisse : prêt demandé → approuvé par un tiers → décaissé → remboursé ou, après P12 jours de retard, en défaut (dette de l'avaliste). Aide : demandée avec justificatif → approuvée par un tiers → payée.
