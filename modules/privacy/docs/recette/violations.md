# Recette — Violations de données

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| 1 | Un salarié signale une violation découverte il y a 80 h | VIO-AAAA-001 ; les DPO sont notifiés ; échéance = découverte + 72 h | |
| 2 | Le salarié tente de l'évaluer | Refus (droit `privacy.manage`) | |
| 3 | Un autre salarié ouvre la violation | Introuvable | |
| 4 | Le DPO tente de clore sans évaluer | Refus « Évaluez la violation » | |
| 5 | Évaluer : risque élevé, confidentialité, 12 personnes | Évaluée | |
| 6 | Clore | Refus : notifier l'autorité | |
| 7 | Notifier l'autorité sans motif de retard | Refus : la notification est tardive | |
| 8 | Notifier avec motif ; clore | Refus : informer les personnes | |
| 9 | Informer les personnes ; clore | Close ; rapport : 1 notifiée, 0 dans le délai | |
| 10 | Violation évaluée « pas de risque » : clore | Close sans notification | |
