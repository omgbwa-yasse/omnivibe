# États — module member_cards

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Card

```mermaid
stateDiagram-v2
  [*] --> issued
  issued --> revoked : revoke
  revoked --> [*]
  replaced --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| revoke | issued | revoked | `member_cards.revoke_card` | member_cards.card.revoked | oui | — | — |

États finaux (objet verrouillé, archivable) : revoked, replaced. Toute autre transition est interdite (409).
