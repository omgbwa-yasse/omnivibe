# États — module historical_archives_portal

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## PortalAccount

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> validated : validate
  pending --> active : activate
  validated --> active : activate
  pending --> rejected : reject
  validated --> rejected : reject
  active --> closed : close
  rejected --> [*]
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | pending | validated | `historical_archives_portal.validate_portalaccount` | historical_archives_portal.account.validated | — | — | — |
| activate | pending, validated | active | `historical_archives_portal.validate_portalaccount` | historical_archives_portal.account.activated | — | guard_activate | — |
| reject | pending, validated | rejected | `historical_archives_portal.validate_portalaccount` | historical_archives_portal.account.rejected | oui | — | — |
| close | active | closed | `historical_archives_portal.validate_portalaccount` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : rejected, closed. Toute autre transition est interdite (409).

## PortalRequest

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> accepted : accept
  submitted --> refused : refuse
  accepted --> [*]
  refused --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | submitted | accepted | `historical_archives_portal.handle_portalrequest` | historical_archives_portal.request.accepted | — | guard_accept | — |
| refuse | submitted | refused | `historical_archives_portal.handle_portalrequest` | historical_archives_portal.request.refused | oui | — | — |

États finaux (objet verrouillé, archivable) : accepted, refused, cancelled. Toute autre transition est interdite (409).
