# Relevés bancaires automatiques

Relevés qui arrivent seuls, et format CAMT.053.

- Le CAMT.053 est converti puis passé à l'import du module Trésorerie : doublons, arrondis, événements et rapprochement restent ceux du module.
- Un relevé d'un autre compte (IBAN) ou d'une autre devise est refusé.
- Flux : `demo` ou GoCardless Bank Account Data (`OMNI_GOCARDLESS_SECRET_ID`, `OMNI_GOCARDLESS_SECRET_KEY`) ; relève toutes les 4 heures.
- Il n'existe pas d'agrégateur couvrant les banques camerounaises : pour elles, l'import CAMT.053, OFX ou CSV reste la voie.
