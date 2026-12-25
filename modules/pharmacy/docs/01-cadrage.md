# 01 — Cadrage : 41 Pharmacie (`pharmacy`)

**Objet** : fiches médicaments sur les articles du catalogue, ordonnances, délivrance par lot (premier périmé, premier sorti), alerte de péremption, registre des stupéfiants, part de l'assureur.
**Utilisateurs** : pharmacien (ordonnances, stupéfiants), préparateur (délivrance), administrateur.
**Dépendances** : 9 Contacts, 120 Produits, 19 Stock (lots, dates de péremption, sorties), 17 Ventes (factures). Le 20 Point de vente et le 26 Moteur fiscal du catalogue restent facultatifs : la caisse peut encaisser les factures produites.
**Normes** : DCI (OMS), classification ATC, registre des stupéfiants (traçabilité lot, patient, prescripteur, ordonnance).

## Règles
| Code | Règle |
|------|-------|
| RG01 | Un médicament « sur ordonnance » ou stupéfiant n'est délivré qu'avec une ordonnance |
| RG02 | Stupéfiant : patient obligatoire, une ligne au registre par lot délivré, jamais modifiée |
| RG03 | Sortie par lot, le plus proche de la péremption d'abord ; jamais un lot périmé |
| RG04 | Refus si le stock non périmé est insuffisant |
| RG05 | Pas plus que la quantité restant à servir ; seulement les médicaments de l'ordonnance ; ordonnance partiellement puis entièrement servie |
| RG06 | Ordonnance acceptée pendant P02 jours (90) ; une prise en charge exige un assureur |
| RG07 | Délivrance modifiable seulement en brouillon |
| RG08 | Facturation : part de l'assureur à l'assureur, le reste au patient (vente comptoir : tout au patient) |

## Paramètres
P01 et P04 numérotation (ORD, DEL), P02 validité des ordonnances, P03 alerte avant péremption (90 jours), P05 taxe (0 %).

## Écrans
Génériques `/apps/pharmacy` : tableau de bord (délivrances et chiffre du jour, ordonnances partielles, lots bientôt périmés, lots périmés en stock), médicaments, ordonnances (action « reste à servir »), délivrances, registre des stupéfiants. Les entrées de stock et les lots se gèrent dans `/apps/stock`.

## Hors périmètre de cette version
Interactions médicamenteuses, substitution par un générique, tiers payant électronique, commandes aux grossistes (module 18 Achats), retours et destruction des périmés.
