# États — module website

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Site

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> online : go_online
  offline --> online : go_online
  online --> offline : go_offline
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| go_online | draft, offline | online | `website.publish_site` | website.site.online | — | guard_online | effect_online |
| go_offline | online | offline | `website.publish_site` | website.site.offline | oui | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## Page

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish
  published --> published : publish
  scheduled --> published : publish
  archived --> published : publish
  draft --> scheduled : schedule
  published --> scheduled : schedule
  archived --> scheduled : schedule
  published --> archived : unpublish
  scheduled --> archived : unpublish
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | draft, published, scheduled, archived | published | `website.publish_page` | website.page.published | — | guard_publish | effect_publish |
| schedule | draft, published, archived | scheduled | `website.publish_page` | — | — | guard_schedule | — |
| unpublish | published, scheduled | archived | `website.publish_page` | website.page.unpublished | — | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## Post

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish
  archived --> published : publish
  published --> archived : unpublish
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | draft, archived | published | `website.publish_post` | website.post.published | — | — | effect_post_publish |
| unpublish | published | archived | `website.publish_post` | — | — | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
