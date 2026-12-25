# 68 — Configuration (v0.2)

| Code | Clé | Défaut |
|------|-----|--------|
| P01 | `numbering.matter_pattern` | `DOS-{YYYY}-{SEQ:4}` |
| P02 | `conflict.organisation_wide` | oui |
| P03 | `engagement.required` | oui |
| P04 | `time.increment_minutes` | 6 |
| P05 | `rate.default_hourly` | 50 000 |
| P06 | `time.lock_days` | 31 |
| P07 | `success_fee.max_rate` | 20 % |
| P08 | `vat.rate` | 19,25 % |
| P09 | `trust.auto_apply` | oui |
| P10 | `numbering.bill_pattern` | `NH-{YYYY}-{SEQ:5}` |
| P11 | `team.restrict_time` | non |
| P12 | `kyc.required` | oui |
| P13 | `time.four_eyes` | non |
| P14 | `budget.block` | non |
| P15 | `kyc.validity_months` | 24 |
| P16 | `disbursement.receipt_from` | 10 000 |

**Listes livrées** : domaines, codes d'activité (l'administratif interne n'est pas facturable), types de débours (déplacements et copies soumis à TVA), juridictions (dont la CCJA).

**Contrôle** : C01 barème horaire saisi (non bloquant).
