# 35 Maintenance — Étape 5 : états

## Ordre de travail

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> planned: plan
  planned --> planned: plan (replanifier)
  planned --> in_progress: start
  in_progress --> on_hold: hold
  on_hold --> in_progress: resume
  in_progress --> done: complete
  done --> validated: validate
  done --> in_progress: reopen
  draft --> cancelled: cancel
  planned --> cancelled: cancel
  on_hold --> cancelled: cancel
  validated --> [*]
  cancelled --> [*]
```

| De | Vers | Action | Permission | Règle | Auto |
|----|------|--------|------------|-------|------|
| draft, planned | planned | plan | plan_work | technicien membre de l'entité | Non |
| planned | in_progress | start | execute_work ou technicien affecté | RG04, RG09 | Non |
| in_progress | on_hold | hold | execute_work ou technicien | motif | Non |
| on_hold | in_progress | resume | execute_work ou technicien | — | Non |
| in_progress | done | complete | execute_work ou technicien | RG12–RG14 | Non |
| in_progress | validated | complete si P05 = non | idem | — | Oui |
| done | validated | validate | validate_work | RG15 | Non |
| done | in_progress | reopen | validate_work | motif | Non |
| draft, planned, on_hold | cancelled | cancel | plan_work | motif | Non |

**Interdites** : toute sortie de `validated` et `cancelled` ; `in_progress → cancelled` (suspendre d'abord) ; `draft → in_progress`. **Verrouillage** : planification modifiable jusqu'à `done` ; temps, pièces et opérations seulement en `in_progress`.

## Demande d'intervention

`new → converted` (accept) ; `new → rejected` (reject, motif). Aucune autre transition.

## Équipement

`in_service ↔ down` (automatique RG09 ou manuel) ; `in_service, down ↔ out_of_service` (manuel, motif) ; `* → scrapped` (motif, aucun OT ouvert, définitif).
