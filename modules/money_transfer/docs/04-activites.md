# 98 — Activités

## Envoi et paiement

```mermaid
flowchart TD
  A[Devis] --> B[Saisie expéditeur, pièce, bénéficiaire] --> C{Contrôle LBC/FT}
  C -- alerte --> H[En attente] --> R{Conformité}
  R -- libère --> D[Disponible]
  R -- refuse --> X[Rejeté + remboursement]
  C -- ok --> D
  D --> P{Code secret}
  P -- erroné --> T[Tentative journalisée] --> Q{P04 atteint ?}
  Q -- oui --> BL[Bloqué → levée conformité]
  P -- bon --> F[Pièce du bénéficiaire, fonds débité] --> PAY[Payé]
  D -- P10 jours --> EXP[Expiré] --> RB[Remboursement au guichet]
```

## Liquidité

Demande d'approvisionnement → approbation par un tiers → exécution (mouvement journalisé). Arrêté de caisse : compté, écart calculé, explication au-delà de P13, validation par un tiers, écart passé sur le fonds.

## Fin de mois

Relevés de commissions par agent (calcul, approbation, paiement) ; règlement de chaque correspondant (calcul, confirmation, règlement avec référence bancaire) ; relevé de change R05 pour la banque centrale.
