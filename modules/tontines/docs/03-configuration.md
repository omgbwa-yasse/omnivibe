# 99 Tontines — Configuration (v0.2)

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `members.min` | 3 | RG01 |
| P02 | `auction.min_kept_rate` | 50 % | RG04 |
| P03 | `session.close_with_missing` | non | RG05 |
| P04 | `loan.max_rate` | 30 % de la caisse | RG16 |
| P05 | `loan.interest_rate` | 10 % par mois | RG16 |
| P06 | `officers.required` | oui | RG21 |
| P07 | `session.quorum` | 50 % | RG22 |
| P08 | `payout.block_debtors` | oui | RG06 |
| P09 | `payout.deduct_debts` | oui | RG11 |
| P10 | `loan.max_months` | 3 | RG16 |
| P11 | `loan.guarantor_from` | 50 000 | RG16 |
| P12 | `loan.default_days` | 30 | RG17 |
| P13 | `aid.min_seniority_months` | 3 | RG18 |
| P14 | `closing.distribute_fund` | oui | RG20 |

Les montants propres à chaque tontine (main, droits d'entrée, amendes de retard et d'absence, solidarité, frais de la maison, nombre maximal de mains, avaliste exigé) sont saisis sur la tontine elle-même.

**Listes livrées** (`defaults.py`, idempotent) : amendes (retard, absence non excusée, arrivée tardive, téléphone, trouble) ; aides (décès, maladie, naissance, mariage) avec plafonds.

**Contrôles** : C01 amendes définies, C02 aides définies (non bloquants).

**Droits** : `collect_session` (trésorier, censeur), `close_session` (président), `pay_pot`, `lend_tontine`, `view_reports`, plus consulter / créer / modifier par objet.
