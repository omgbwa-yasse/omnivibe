# Pack Règles prudentielles — v0.2.0

Règles prudentielles des établissements de crédit et de microfinance (COBAC / BCEAO) : classement des créances, provisions, taux effectif global, usure, ratios et état prudentiel périodique.

## Référentiel
| Objet | Rôle |
|---|---|
| Classe de créance | Barème par jours de retard et taux de provision (installé par défaut) |
| Taux d'usure | Table par catégorie de crédit (tous, consommation, entreprises, microcrédit, découvert) et date d'effet |
| Norme prudentielle | Solvabilité, liquidité, transformation, division des risques, apparentés, immobilisations — limite minimum ou maximum |
| État prudentiel / ligne | Calcul d'une période, validation, transmission au superviseur |

## Règles
- RG01/RG02 Classement par jours de retard et provision.
- RG03 Taux effectif global (frais inclus).
- RG04 Usure : taux de la catégorie en vigueur à la date (sinon « tous crédits », sinon P01) ; au-delà, bloqué ou averti selon le paramètre.
- RG05/RG06 Ratios et portefeuille à risque.
- RG07 État prudentiel : calculé, validé par une autre personne que celle qui l'a préparé, transmis avec la référence du dépôt.
- RG08 Créance restructurée : classée au minimum dans la classe P07 (« sous surveillance »).
- RG09 Si P08 est actif, la provision porte sur l'encours diminué des garanties retenues.

## Paramètres
P01–P06 (v0.1), P07 classe minimale d'une créance restructurée, P08 déduction des garanties.

## API (`/api/compliance_finance/…`)
loan-classes, usury-rates, prudential-norms, prudential-reports (+ `/<id>/compute`, `/<id>/validate`, `/<id>/file`), prudential-lines (lecture).

## Migration 0.1 → 0.2
`0002_v02_usury_norms` crée les tables ; les entités qui ont déjà le barème reçoivent les six normes par défaut.

## Recette
`pytest country_packs/compliance_finance` : barème, TEG, usure par catégorie et date, restructuration, garanties, état prudentiel à quatre yeux. Le module microfinance s'appuie sur `classify_loan` et `check_usury` : sa suite est rejouée avec le pack.

## Historique
- 0.2.0 — table d'usure, créances restructurées, garanties, normes et état prudentiel.
- 0.1.0 — classement, provisions, TEG, usure simple, ratios.
