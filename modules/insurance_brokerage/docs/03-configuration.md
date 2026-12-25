# 67 — Configuration (v0.2)

| Code | Clé | Défaut |
|------|-----|--------|
| P01 | `numbering.policy_pattern` | `POL-{YYYY}-{SEQ:5}` |
| P02 | `numbering.quote_pattern` | `COT-{YYYY}-{SEQ:5}` |
| P03 | `agreement.required` | oui |
| P04 | `premium.credit_days` | 0 |
| P05 | `renewal.notice_days` | 45 |
| P06 | `claim.declaration_days` | 5 |
| P07 | `policy.default_months` | 12 |
| P08 | `commission.default_rate` | 10 % |
| P09 | `numbering.remittance_pattern` | `BRD-{YYYY}-{SEQ:4}` |
| P10 | `numbering.claim_pattern` | `SIN-{YYYY}-{SEQ:5}` |
| P11 | `mandate.required` | oui |
| P12 | `premium.max_installments` | 4 |
| P13 | `cancel.no_refund_after_claim` | oui |
| P14 | `claim.payout_days` | 8 |
| P15 | `complaint.ack_days` | 10 |
| P16 | `complaint.answer_days` | 60 |

**Listes livrées** : branches CIMA (taux de taxe du Cameroun à ajuster), garanties usuelles (automobile, incendie, santé ; RC automobile obligatoire), pièces de sinistre.

**Contrôles** : C01 compagnie agréée (bloquant), C02 conventions saisies.

**Droits** : `issue_policy`, `collect_policy`, `cancel_policy`, `change_claim`, `send_remittance`, `handle_complaint`, `view_reports`.
