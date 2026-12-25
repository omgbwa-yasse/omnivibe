# 32 Paie — Étape 5 : diagrammes d'états

## Période de paie (`PayPeriod`)

```mermaid
stateDiagram-v2
  [*] --> open : open_period (payroll.prepare, RG08)
  open --> calculated : calculate (payroll.prepare)
  calculated --> calculated : calculate (recalcul idempotent)
  calculated --> validated : validate (payroll.validate, SoD1, RG14)
  validated --> calculated : unvalidate (payroll.validate)
  validated --> closed : close (payroll.close, RG12)
  closed --> [*]
```

| De | Vers | Service | Permission | Condition | Événement |
|----|------|---------|------------|-----------|-----------|
| — | open | `open_period` | prepare | Aucune autre période non close (RG08) ; pas avant la dernière | — |
| open, calculated | calculated | `calculate` | prepare | Présences clôturées si P07 (RG07) | `payroll.calculated` (N02) |
| calculated | validated | `validate` | validate | Autre personne que le dernier calculateur (SoD1) ; aucune anomalie bloquante (RG14) | `payroll.validated` |
| validated | calculated | `unvalidate` | validate | — | — |
| validated | closed | `close` | close | Numérotation sans trou, empreinte, déclarations figées | `payroll.closed` (N03) |

Interdits : toute transition depuis `closed` (RG13 : correction par rappel) ; calcul d'une période validée ; suppression d'une période ou d'un bulletin clos (garde-fou, tous chemins).

## Bulletin (`Payslip`)

Pas d'état propre : il suit sa période. Il est recréé à chaque calcul tant que la période n'est pas validée, reçoit numéro et empreinte à la clôture, puis `distributed_at` à la diffusion.

## Anomalie (`PayAnomaly`)

`ouverte → acquittée` (non bloquante, commentaire obligatoire). Une anomalie bloquante ne s'acquitte pas : on corrige la source et on recalcule.

## Version datée (rubrique, constante, barème)

Une nouvelle version ferme la précédente la veille de sa date d'effet. Interdit : une date d'effet antérieure ou égale à la fin de la dernière période close, ou une version d'une rubrique système par un utilisateur (RG01, RG02, RG05).
