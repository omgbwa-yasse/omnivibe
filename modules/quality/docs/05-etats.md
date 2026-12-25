# 38 Qualité — États

## Non-conformité
```mermaid
stateDiagram-v2
  [*] --> declared : create_nonconformity
  declared --> analysis : start_analysis
  declared --> in_treatment : create_action (gravité < P03)
  analysis --> in_treatment : create_action (RG02)
  in_treatment --> to_verify : dernière action terminée (RG03, auto)
  to_verify --> in_treatment : action non efficace / nouvelle action (RG05)
  to_verify --> closed : toutes efficaces (auto)
  declared --> closed : close_minor (P06, mineure)
  analysis --> closed : close_minor
  declared --> cancelled : cancel
  analysis --> cancelled : cancel
  in_treatment --> cancelled : cancel
  to_verify --> cancelled : cancel
```

| De | Vers | Déclencheur | Permission | Règle |
|----|------|-------------|------------|-------|
| — | declared | create_nonconformity | quality.declare | RG01, RG07 |
| declared | analysis | start_analysis | responsable / quality.manage | — |
| declared, analysis | in_treatment | create_action | responsable / quality.handle | RG02 |
| in_treatment | to_verify | complete_action / cancel_action | automatique | RG03 |
| to_verify | closed | verify_action (toutes efficaces) | quality.verify | RG04, RG05 |
| to_verify | in_treatment | verify_action (non efficace) ou create_action | — | RG05 |
| declared, analysis | closed | close_minor | quality.manage | P06, gravité mineure, correction renseignée |
| ≠ closed | cancelled | cancel_nonconformity | quality.manage | RG06 |

Interdit : toute modification d'une NC close ou annulée ; analyse d'une NC en vérification.

## Action
```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> in_progress : start_action
  planned --> done : complete_action
  in_progress --> done : complete_action
  done --> verified : verify_action
  planned --> cancelled : cancel_action
  in_progress --> cancelled : cancel_action
```
`verified` porte `effective` (vrai / faux). Une action vérifiée n'est plus modifiable.

## Revue de direction
`draft` → `held` (hold_review : entrées figées, RG10). Une revue tenue n'est plus modifiable, sauf ajout de décisions.
