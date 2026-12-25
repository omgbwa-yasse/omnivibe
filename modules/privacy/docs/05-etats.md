# 125 Protection des données personnelles — États

## Traitement
`draft` → `active` (activate : RG02–RG05, RG03) → `retired` (retire, avec motif). Un traitement retiré se réactive par `activate`. Modifier un traitement actif ne change pas son état ; la modification est journalisée.

## Analyse d'impact
| De | Vers | Service | Condition |
|----|------|---------|-----------|
| — | draft | `save_dpia` | DPO ou propriétaire du traitement |
| draft | submitted | `submit_dpia` | risques, mesures et risque résiduel renseignés |
| submitted | validated | `review_dpia(accepted=True)` | `manage`, pas l'auteur ; risque élevé ⇒ consultation préalable cochée |
| submitted | draft | `review_dpia(accepted=False)` | motif |
| validated | draft | `save_dpia` | révision (nouvelle version) |

## Demande
```mermaid
stateDiagram-v2
  [*] --> received
  received --> in_progress : assign / verify
  in_progress --> answered : answer
  received --> rejected : reject
  in_progress --> rejected : reject
  answered --> closed : close
  rejected --> closed : close
```
- Les transitions interdites sont les retours en arrière et la réponse sans vérification d'identité (RG07).
- La prolongation ne change pas l'état ; elle n'est possible qu'une fois, avant l'échéance initiale ou le jour même.

## Violation
`open` → `assessed` (assess) → `closed` (close, RG11). Les notifications à l'autorité et aux personnes sont des faits datés, pas des états. Une violation close ne se rouvre pas : un nouvel élément donne lieu à une nouvelle déclaration qui cite la précédente.
