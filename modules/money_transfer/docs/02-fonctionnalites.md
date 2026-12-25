# 98 Transfert d'argent et change — Fonctionnalités (v0.2)

## Sous-domaines

| Code | Sous-domaine | Fonctionnalités |
|------|--------------|-----------------|
| SD01 | Paramétrage | Devises, motifs d'envoi, pièces d'identité, corridors, grilles de frais |
| SD02 | Réseau | Points de service (agences, agents, sous-agents), correspondants, cycle actif / suspendu / résilié |
| SD03 | Liquidité | Fonds de caisse par agent et devise, journal des mouvements, approvisionnements et retraits, arrêtés de caisse |
| SD04 | Prix | Grille de frais, cours publiés avec marges d'achat et de vente |
| SD05 | Transferts | Devis, envoi, mise en attente conformité, paiement par code secret, paiement chez le correspondant, annulation, expiration, modification du bénéficiaire |
| SD06 | Change manuel | Achat et vente de devises, bordereau numéroté, annulation du jour |
| SD07 | Commissions et règlements | Relevés de commissions des agents, règlements des correspondants |
| SD08 | Pilotage | Rapports R01–R08, tableau de bord, traitement de nuit |

## Fonctionnalités

| Code | Fonctionnalité | Règles |
|------|----------------|--------|
| F01 | Devis : frais, taux, montant reçu, total à payer avant l'envoi | RG01, RG03 |
| F02 | Envoi : contrôle LBC/FT, encaissement (module 28), code secret affiché une fois, fonds de caisse crédité | RG02, RG05, RG19, RG23 |
| F03 | Paiement au guichet par code secret et pièce du bénéficiaire | RG04, RG07, RG08, RG09 |
| F03b | Paiement constaté chez le correspondant (référence) | RG22 |
| F04 | Annulation, refus conformité, remboursement des transferts expirés | RG10, RG19 |
| F05 | Opération de change (achat / vente), annulation du jour | RG04, RG11, RG12, RG15 |
| F06 | Publication des cours | RG03, RG14 |
| F07 | Approvisionnement et retrait de fonds de caisse | RG16, RG17 |
| F08 | Arrêté de caisse et écart | RG18 |
| F09 | Modification du bénéficiaire | RG20 |
| F10 | Relevé de commissions d'un agent | RG21 |
| F11 | Règlement d'un correspondant | RG22 |
| F12 | Gestion du réseau (suspension, résiliation, fin de contrat) | RG24 |
| F13 | Rapports et traitement de nuit | RG19, RG24 |

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Les frais viennent de la grille du corridor : première tranche qui couvre le montant (fixe + pourcentage) |
| RG02 | Corridor et agent ouverts ; mode de paiement offert ; plafonds par transfert, par expéditeur et par jour, par mois, plafond journalier de l'agent |
| RG03 | Seul un cours publié et récent (P02) est utilisé ; la paire inverse est acceptée |
| RG04 | Un fonds de caisse ne devient jamais négatif |
| RG05 | Le code secret est affiché une seule fois ; seul son empreinte est conservée |
| RG06 | Un transfert en attente est libéré par la conformité, jamais par celui qui l'a envoyé |
| RG07 | Chaque tentative de paiement est journalisée ; au-delà de P04 codes erronés, le paiement est bloqué jusqu'à levée par la conformité |
| RG08 | L'agent payeur est actif, autorisé à payer et situé dans le pays de destination |
| RG09 | La pièce du bénéficiaire est relevée au paiement |
| RG10 | L'annulation rembourse le principal ; les frais selon P05 ou dans les P06 minutes |
| RG11 | Opération de change au cours affiché, marge enregistrée, annulable le jour même |
| RG12 | À partir de P07 : pièce d'identité, motif et contrôle LBC/FT |
| RG14 | Un cours publié n'est plus modifié ; publication réservée au droit `publish_rate` |
| RG15 | Devise négociée, dans ses plafonds, agent doté d'un comptoir de change |
| RG16 | Tout mouvement de fonds de caisse est journalisé avec le solde après |
| RG17 | Un approvisionnement ou retrait est approuvé par une autre personne que le demandeur |
| RG18 | Écart de caisse au-delà de P13 expliqué ; validé par une autre personne ; l'écart est passé sur le fonds |
| RG19 | Transfert non retiré après P10 jours : expiré, remboursé au retour de l'expéditeur |
| RG20 | Modification du bénéficiaire d'un transfert disponible uniquement, appliquée par la conformité, nouveau nom filtré, frais P12 |
| RG21 | Commission de l'agent : sa part de la moitié des frais nets de la part du correspondant, et de la marge de change ; relevés sans chevauchement, approuvés par un tiers |
| RG22 | Règlement du correspondant : principal payé de son côté + sa part de frais ; référence bancaire exigée |
| RG23 | Pièce de l'expéditeur à partir de P11 (GAFI R16) ; justificatif du motif quand le motif l'exige |
| RG24 | Agent : contrat cohérent, agrément pour les sous-agents (P14), résiliation après fonds à zéro et commissions payées, suspension automatique à la fin du contrat |
