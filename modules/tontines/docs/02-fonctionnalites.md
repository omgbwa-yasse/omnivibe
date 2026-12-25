# 99 Tontines — Fonctionnalités (v0.2)

## Sous-domaines

| Code | Sous-domaine | Fonctionnalités |
|------|--------------|-----------------|
| SD01 | Paramétrage | Types d'amende (montant, application automatique), types d'aide (plafond, justificatif) |
| SD02 | Constitution | Tontine (main, fréquence, mode de désignation, droits d'entrée, amendes, solidarité), membres et mains, avaliste, ayant droit, bureau élu, démarrage et calendrier |
| SD03 | Séances | Présences et procurations, quorum, cotisations, amendes, dettes |
| SD04 | Bénéficiaire | Ordre, tirage, enchères ; versement du lot net des dettes ; cession de main ; échange de rang |
| SD05 | Caisse | Mouvements, prêts aux membres, remboursements, défaut, aides de solidarité |
| SD06 | Clôture | Bilan par membre, partage de la caisse, nouveau cycle |

## Fonctionnalités

| Code | Fonctionnalité | Règles |
|------|----------------|--------|
| F01 | Constituer la tontine, inscrire les membres, élire le bureau, encaisser les droits d'entrée, démarrer | RG01, RG21 |
| F02 | Tenir une séance : présences, cotisations, amendes | RG02, RG03, RG15, RG22 |
| F03 | Enchères | RG04 |
| F04 | Clôturer la séance et désigner le bénéficiaire | RG05, RG06, RG07, RG22 |
| F05 | Verser le lot | RG11 |
| F06 | Céder une main, échanger un rang | RG12, RG13 |
| F07 | Régler une dette, la passer à l'avaliste, l'abandonner | RG19 |
| F08 | Exclure un membre, enregistrer un départ | RG14 |
| F09 | Prêter, rembourser, constater le défaut | RG16, RG17 |
| F10 | Accorder une aide | RG18 |
| F11 | Clôturer le cycle, partager la caisse, renouveler | RG20 |
| F12 | Relevés R01–R05, tableau de bord, traitement de nuit | — |

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Démarrage : au moins P01 membres, droits d'entrée payés, rangs distincts en ordre fixe ; une séance par main ; mains entre 1 et le maximum ; conditions figées une fois la tontine en cours ; pas de nouvel inscrit après le démarrage (cession de main) |
| RG02 | Une cotisation par membre et par séance, du montant exact (main × nombre de mains) ; pas de cotisation sur une séance close |
| RG03 | Cotisation après la date de la séance : amende de retard, payée avec elle |
| RG04 | Enchère d'un membre éligible ; le gagnant garde au moins P02 % du lot ; chaque enchère dépasse la meilleure |
| RG05 | Clôture refusée s'il manque des cotisations, sauf P03 : la cotisation manquante devient une dette, avec l'amende d'absence (sauf absence excusée) |
| RG06 | Bénéficiaire : rang, tirage ou meilleure enchère parmi les membres non encore servis ; avec P08, un membre endetté passe après les autres |
| RG07 | Avaliste exigé du bénéficiaire, sauf pour la dernière main ; un membre n'est pas son propre avaliste |
| RG11 | Lot = cotisations − enchère − frais de la maison ; avec P09 les dettes du bénéficiaire sont retenues ; paiement mobile ou bancaire avec référence |
| RG12 | Cession d'une main non servie, sans dette, approuvée par une autre personne que le demandeur ; le nouveau titulaire reprend le rang |
| RG13 | Échange de rang entre deux membres non servis, en ordre fixe, approuvé par un tiers |
| RG14 | Membre exclu ou parti après avoir été servi : les cotisations restantes deviennent une dette portée par l'avaliste ; non servi : ses cotisations lui sont rendues à la clôture |
| RG15 | Amende manuelle au montant de son type ; payée dans la caisse ; remise par le bureau avec un motif |
| RG16 | Prêt à un membre actif : au plus P04 % de la caisse, P10 mois, un prêt à la fois, avaliste à partir de P11 ; intérêt P05 % par mois ; approuvé par un tiers ; décaissé dans la limite de la caisse |
| RG17 | Remboursement jusqu'au restant dû ; prêt en retard de plus de P12 jours : en défaut, le restant devient une dette de l'avaliste |
| RG18 | Aide : membre actif depuis P13 mois, dans le plafond du type, justificatif si exigé, approuvée par un tiers, payée dans la limite de la caisse |
| RG19 | Les règlements soldent les dettes les plus anciennes ; abandon avec motif |
| RG20 | Clôture du cycle : séances closes, lots versés, aucun prêt en cours ; bilan par membre ; caisse partagée au prorata des mains (P14) ; nouveau cycle avec les mêmes conditions, membres et bureau, caisse reportée |
| RG21 | Un titulaire par rôle du bureau ; président et trésorier exigés pour démarrer (P06) |
| RG22 | Quorum de P07 % présents ou représentés quand les présences sont relevées ; procuration nommée |
