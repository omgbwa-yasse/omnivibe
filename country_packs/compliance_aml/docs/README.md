# Pack Conformité LBC/FT — v0.2.0

Lutte contre le blanchiment de capitaux et le financement du terrorisme (règlement CEMAC / UEMOA, recommandations du GAFI). Le pack est appelé par les modules financiers (microfinance, transfert d'argent, tontines) avant chaque opération.

## Référentiel
| Objet | Rôle |
|---|---|
| Liste de surveillance / entrée | Sanctions (ONU, UE, nationales), personnes politiquement exposées, liste interne |
| Risque pays | Juridictions sous surveillance renforcée ou à haut risque (listes GAFI) |
| Dossier de vigilance client | Niveau (simplifiée, standard, renforcée), pièce, origine des fonds, bénéficiaires effectifs, score, prochaine revue |
| Opération | Journal des opérations contrôlées |
| Alerte | Correspondance liste, PPE, seuil espèces, fractionnement, vigilance insuffisante, pays à haut risque |
| Lot de déclaration | Déclaration périodique des opérations en espèces au-dessus du seuil à la cellule de renseignement financier |

## Règles
- RG01 Correspondance sur une liste de sanctions : opération bloquée (noms normalisés, ordre des mots et accents ignorés).
- RG02 PPE : vigilance renforcée exigée.
- RG03 Espèces au-dessus du seuil (P02) : alerte, sans blocage.
- RG04 Fractionnement : cumul sur la fenêtre P03 au-dessus du seuil.
- RG05 Niveau de vigilance insuffisant, client inconnu ou pièce expirée : bloqué.
- RG06/RG07 Cycle de l'alerte ; l'instructeur ne déclare pas lui-même (quatre yeux).
- RG09 Pays à haut risque : alerte et vigilance renforcée exigée ; pays sous surveillance : +20 au score.
- RG10 Notation : PPE 40, pays à haut risque 40 (surveillance 20), espèces 20, relation à distance 15 ; faible < 30 ≤ moyen < 60 ≤ élevé. Revue tous les P08/P09/P10 mois ; P11 bloque les opérations d'un client dont la revue est dépassée. La vigilance renforcée exige l'origine des fonds et les bénéficiaires effectifs.
- RG11 Lot de déclaration : reprend les alertes « seuil » non déclarées de la période ; transmis avec la référence de la cellule par une autre personne que celle qui l'a préparé.

## Paramètres
P01–P07 (v0.1 : seuils, fenêtre, conservation P07 en années), P08 revue risque élevé (12 mois), P09 moyen (24), P10 faible (60), P11 blocage si revue dépassée (non).

## États
R01 revues à faire (30 jours et dépassées), R02 statistiques des alertes par type et issue, R03 opérations au-delà de la durée de conservation.

## API (`/api/compliance_aml/…`)
watchlists, watchlist-entrys, customer-due-diligences (+ `/<id>/rate`), operations, alerts (+ review, report, dismiss), country-risks, declaration-batches (+ `/<id>/prepare`, `/<id>/submit`).

## Migration 0.1 → 0.2
`0002_v02_country_review_batches` ajoute les champs et objets ; les dossiers déjà vérifiés reçoivent leur prochaine revue selon la périodicité par défaut. Réversible.

## Recette
`pytest country_packs/compliance_aml` : listes, PPE, seuil, fractionnement, cycle d'alerte, droits, pays à haut risque, notation et revue, lot de déclaration à quatre yeux.

## Historique
- 0.2.0 — risque pays, notation du client et revue périodique, lots de déclaration, états R01–R03.
- 0.1.0 — listes, vigilance, contrôle d'opération, alertes.
