# 129 Formation et compétences — Étape 5 : diagrammes d'états

## Session

```mermaid
stateDiagram-v2
  [*] --> draft : create_session
  draft --> open : open
  draft --> confirmed : confirm (N02)
  open --> confirmed : confirm (N02)
  open --> held : held
  confirmed --> held : held
  open --> closed : close
  confirmed --> closed : close
  held --> closed : close
  draft --> cancelled : cancel (motif)
  open --> cancelled : cancel (motif)
  confirmed --> cancelled : cancel (motif, N03)
```

Toutes les transitions : `training.manage`. Interdits : émargement en brouillon, close ou annulée ; inscription sur une session réalisée, close ou annulée (RG12) ; suppression d'une session réalisée ou close.

## Inscription

`registered ⇄ waitlisted` (capacité, RG09) → `withdrawn` (désistement, annulation, sortie RG17) ; à la clôture : `passed`, `failed` ou `no_show` (RG13), définitifs.

## Besoin

`requested → manager_ok → approved → planned → done` ; `rejected` (motif) depuis `requested` ou `manager_ok`. Un besoin créé par le responsable naît `approved` ; par un manager, `manager_ok`. Annulation d'une session : `planned → approved`.

## Habilitation

`valid → expired` (tâche quotidienne) ; `valid | expired → revoked` (motif, `training.manage`). Jamais supprimée.

## Plan annuel

`draft → approved → closed` ; clos = non modifiable (RG11), reportable sur N+1.

## Évaluation de compétence

`proposed → validated | rejected` (manager du salarié, jamais le salarié lui-même) ; une évaluation par le manager naît `validated`.
