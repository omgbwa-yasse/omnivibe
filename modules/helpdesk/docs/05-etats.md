# 134 Helpdesk — Étape 5 : états

```mermaid
stateDiagram-v2
  [*] --> new
  new --> assigned: assign
  assigned --> assigned: assign
  new --> in_progress: start
  assigned --> in_progress: start
  in_progress --> waiting: wait
  waiting --> in_progress: resume / réponse du déclarant
  in_progress --> resolved: resolve
  waiting --> resolved: resolve
  resolved --> closed: close / auto
  resolved --> in_progress: reopen
  closed --> in_progress: reopen (≤ P04 jours)
  new --> cancelled: cancel
  assigned --> cancelled: cancel
  in_progress --> cancelled: cancel
  waiting --> cancelled: cancel
```

| Action | Depuis | Qui |
|--------|--------|-----|
| assign | new, assigned, in_progress, waiting | `assign` |
| start | new, assigned | `handle` ou agent affecté |
| wait, resume, resolve | voir diagramme | `handle` ou agent affecté |
| close | resolved | déclarant, `handle` |
| reopen | resolved, closed (≤ P04) | déclarant, `handle` |
| cancel | new, assigned, in_progress, waiting | déclarant (si new), `assign` |

**Interdites** : toute sortie de cancelled ; closed → * après P04 jours ; resolve sans texte.

## Équipement
`in_stock ↔ assigned` (attribuer / restituer), `in_stock, assigned → in_repair → in_stock`, `* → retired` (motif, RG10, définitif).
