# 34 Recrutement — Étape 5 : diagrammes d'états

## Demande de recrutement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> submitted : submit (demandeur)
  submitted --> hr_ok : validate (approve_requisition) [hors plan ou > P02]
  submitted --> approved : validate [sinon]
  hr_ok --> approved : approve (approve_requisition, pas le valideur — RG02)
  submitted --> rejected : reject (motif)
  hr_ok --> rejected : reject (motif)
  draft --> cancelled : cancel
  submitted --> cancelled : cancel
  approved --> cancelled : cancel [aucune offre publiée]
```

Interdits : modifier hors brouillon ; approuver sa propre validation.

## Offre

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish (manage)
  published --> paused : pause
  paused --> published : publish
  published --> filled : automatique (RG10) ou fill
  paused --> filled : fill
  draft --> cancelled : cancel
  published --> cancelled : cancel
  paused --> cancelled : cancel
```

## Candidature

```mermaid
stateDiagram-v2
  [*] --> open
  open --> open : move (étape, tracé StageMove)
  open --> rejected : reject (motif, message RG08)
  open --> withdrawn : withdraw (motif)
  open --> transferred : transfer
  open --> hired : hire (offres.hire uniquement, RG07, RG12)
  rejected --> open : reopen (manage, tracé)
  withdrawn --> open : reopen
```

## Entretien

`planned → done | cancelled | no_show` ; modification seulement à `planned`.

## Évaluation

`draft → submitted` (figée, RG09).

## Proposition d'embauche

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> pending_approval : submit [salaire > indicatif]
  draft --> approved : submit [sinon]
  pending_approval --> approved : approve (approve_offer, pas le rédacteur)
  pending_approval --> draft : refuse (motif)
  approved --> sent : send (candidature → étape offer)
  sent --> accepted : accept
  sent --> declined : decline (candidature clôturée)
  sent --> expired : automatique (date limite)
  draft --> withdrawn : withdraw
  approved --> withdrawn : withdraw
  sent --> withdrawn : withdraw
```

| De | Vers | Permission | Règle | Automatique |
|----|------|------------|-------|-------------|
| accepted | (embauche) | `recruitment.hire` | RG12, D1 | Non |
| sent | expired | — | P13 | Oui (quotidien) |

## Candidat

`active → anonymized` (automatique, RG05) ; irréversible.
