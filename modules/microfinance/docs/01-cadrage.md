# 66 Microfinance — Cadrage (v0.2)

## Objectif
Tenir l'épargne et le crédit d'un EMF dans les règles prudentielles et LBC/FT.

## Utilisateurs
Caissier, chef caissier, agent de crédit, comité de crédit, chef d'agence, responsable conformité, comptable, administrateur du module.

## Volumes
Une à vingt agences, 500 à 50 000 sociétaires, 50 à 2 000 opérations de caisse par jour et par agence.

## Dépendances
9 Contacts ; packs compliance_finance et compliance_aml. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Réglementation COBAC (CEMAC) / BCEAO (UMOA) : classement et provisionnement des créances, TEG et taux d'usure, PAR, vigilance clientèle.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Sociétaire | `Member` |
| Compte d'épargne | `SavingsAccount` |
| Crédit | `Loan` |
| Échéance | `Installment` |
| Garantie | `Guarantee` |

## Sous-domaines couverts
SD01–SD13 : voir `01b-referentiel.md` (référentiels, sociétaires, épargne, caisse, instruction, décision, garanties, décaissement et remboursement, restructuration et recouvrement, provisions, pilotage, exploitation, comptabilisation).

Règles, paramètres, contrôles et rapports : `02-fonctionnalites.md`, `03-configuration.md` ; diagrammes : `04-activites.md`, `05-etats.md`, `06-classes.md` (générés) ; traçabilité : `07-tracabilite.md`.

## Hors périmètre (add-ons)
Déclaration à la centrale des risques, portail sociétaire, SMS de rappel, mobile banking, intérêts courus non échus.

## Points ouverts
- Valeurs par défaut (taux, seuils, décotes) à valider par chaque client et par pack pays.
- Écrans dédiés (guichet de caisse rapide, offre de crédit imprimable) : l'interface générique `/apps/microfinance` couvre tout, mais sans saisie optimisée pour le guichet.
