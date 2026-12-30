# Configuration — Marchés publics

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 à P04 | `numbering.notice`, `.bid`, `.contract`, `.statement` | `AVI-`, `REP-`, `MAR-`, `DEC-{YYYY}-{SEQ:4}` | Numéros sans trou, remis à zéro chaque année |
| P05 | `decision.min_score` | 60 | RG04 |
| P06 | `decision.four_eyes` | oui | RG04 : deux personnes pour la décision |
| P07 | `file.four_eyes` | oui | RG06 : deux personnes par pièce |
| P08 | `submission.proof` | oui | RG11 |
| P09 | `pricing.tax_rate` | 19,25 | Taxe proposée |
| P10 | `pricing.min_margin` | 10 | RG08 |
| P11 | `alerts.days` | 30 | N05, N06, N08 |
| P12 | `working_days` | `careful` | RG12 : prudent retient toujours la date la plus tôt |

Une petite équipe d'une seule personne met P06 et P07 à « non ».

## Listes livrées
Règles des pays (Cameroun, autre), 27 types de pièces, 9 critères, 8 motifs de perte, jours fériés à date fixe. Relancer l'installation ne crée aucun doublon et n'écrase rien.

## Contrôles
| Code | Contrôle | Bloquant |
|---|---|---|
| C01 | Un jeu de règles actif | oui |
| C02 | Un critère de décision actif | oui |
| C03 | Règles comparées aux textes et cochées « vérifié » | non |
| C04 | Jours fériés mobiles de l'année ajoutés | non |
