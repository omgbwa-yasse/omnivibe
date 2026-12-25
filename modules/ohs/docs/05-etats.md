# 128 SST — Étape 5 : états

```mermaid
stateDiagram-v2
  [*] --> reported
  reported --> investigating: start_investigation
  reported --> actions: add_action
  investigating --> actions: add_action
  investigating --> closed: close (RG10)
  actions --> closed: close (RG10)
  reported --> dismissed: dismiss (RG11)
  investigating --> dismissed: dismiss (RG11)
```

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved: approve (RG17-19)
  requested --> rejected: reject
  requested --> cancelled: cancel
  approved --> closed: close
  approved --> expired: tâche quotidienne
```

Inspection : `planned → done | cancelled`. EPI : `issued → returned | lost`. Action : `open ↔ done | cancelled`, piloté par la tâche (RG13). Risque : `active → archived`.

Transitions interdites : tout ce qui part de `closed` ou `dismissed` ; classer un accident déclaré ; approuver son propre permis ; enregistrer une inspection déjà réalisée.
