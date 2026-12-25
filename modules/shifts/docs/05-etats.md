# 05 — États du module 78

## Planning (`Roster`)

```mermaid
stateDiagram-v2
  [*] --> draft : create_roster (shifts.plan)
  draft --> published : publish (shifts.publish) — aucun problème bloquant
  published --> locked : lock (shifts.lock)
  locked --> published : reopen (shifts.admin) — motif obligatoire
```

| De | Vers | Service | Permission | Condition | Événement |
|----|------|---------|------------|-----------|-----------|
| — | draft | `roster.create_roster` | plan | RG15, pas de chevauchement avec un autre planning de l'unité | — |
| draft | published | `roster.publish` | publish | Aucun problème bloquant (RG01, RG03, RG05–RG09 si P10) | `shifts.published` (N01) |
| published | locked | `roster.lock` | lock | — | `shifts.locked` (heures par employé, pour la paie) |
| locked | published | `roster.reopen` | admin | Motif | `shifts.alert` |

Interdit : draft → locked ; toute modification d'un quart d'un planning verrouillé (RG14) ; retour à draft.

## Quart (`Shift`)

| De | Vers | Service | Condition |
|----|------|---------|-----------|
| — | planned | `add_shift`, `generate`, `copy_week`, `import_shifts` | RG01–RG11 |
| planned | planned | `update_shift` | Motif si publié ; `ShiftChange` ; N02 |
| planned | (supprimé) | `cancel_shift` | Planning brouillon |
| planned | cancelled | `cancel_shift` ou évènement RH (F16) | Planning publié : motif ; N02 |

## Échange (`SwapRequest`)

```mermaid
stateDiagram-v2
  [*] --> requested : request_swap (demandeur, RG12, P03)
  requested --> accepted : answer oui (collègue)
  requested --> rejected : answer non (collègue)
  accepted --> approved : decide oui (shifts.approve, SoD1, contrôles)
  accepted --> rejected : decide non
  requested --> cancelled : cancel (demandeur)
  accepted --> cancelled : cancel (demandeur)
```

À l'approbation, les quarts changent d'employé, chaque changement est tracé (`ShiftChange`), et `shifts.swapped` (N05) est émis.
