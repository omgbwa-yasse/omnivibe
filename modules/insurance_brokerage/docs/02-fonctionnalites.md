# 67 Courtage en assurance — Fonctionnalités (v0.2)

| Code | Fonctionnalité | Règles |
|------|----------------|--------|
| F01 | Enregistrer le mandat du client | RG12 |
| F02 | Demander des cotations, comparer les offres | RG01, RG02 |
| F03 | Accepter une offre : police en brouillon | RG03, RG12 |
| F04 | Détailler garanties et objets, émettre : facture (module 17), échéancier, commission de l'apporteur | RG13, RG14 |
| F05 | Encaisser la prime, activer la garantie | RG04, RG15 |
| F06 | Avenant | RG05 |
| F07 | Renouvellement | RG06 |
| F08 | Bordereau de reversement à la compagnie | RG07, RG08 |
| F09 | Sinistre : déclaration, envoi, pièces, expertise, règlement | RG09, RG10, RG11, RG19 |
| F10 | Indemnité reçue puis reversée au client | RG20 |
| F11 | Attestation d'assurance | RG16 |
| F12 | Résiliation et ristourne | RG17 |
| F13 | Commissions des apporteurs | RG18 |
| F14 | Réclamations | RG21 |
| F15 | Rapports R01–R08, traitement de nuit | RG04, RG14 |

## Règles

| Code | Règle |
|------|-------|
| RG01 | Commission selon la convention compagnie × branche (taux de renouvellement distinct) ; sans convention, refus si P03 |
| RG02 | Prime totale = prime nette + accessoires + taxe de la branche |
| RG03 | Une cotation acceptée est close |
| RG04 | Pas de garantie avant paiement (art. 13), sauf crédit de P04 jours ; suspension des polices impayées |
| RG05 | Avenant sur police en vigueur, prime au prorata de la période restante |
| RG06 | Renouvellement d'une police en vigueur ou échue |
| RG07 | Le bordereau reprend les polices entièrement encaissées non encore reversées ; net = brut − commission |
| RG08 | Primes détenues au-delà du délai de la compagnie signalées (R02) |
| RG09 | Sinistre couvert par une police en vigueur à la date du sinistre |
| RG10 | Déclaration tardive (au-delà de P06 jours) signalée |
| RG11 | Règlement plafonné au capital assuré |
| RG12 | Placement réservé aux clients ayant un mandat actif pour la branche (P11) |
| RG13 | Garanties de la branche de la police, modifiables seulement en brouillon ; garanties obligatoires présentes à l'émission ; prime nette = somme des garanties |
| RG14 | 1 à P12 échéances ; la garantie court tant que les échéances échues sont payées |
| RG15 | Chaque encaissement est enregistré et imputé aux échéances les plus anciennes |
| RG16 | Attestation : police en vigueur, numéro, validité jusqu'à la fin de la période payée, une seule valide par objet ; annulée si la police est suspendue, résiliée ou l'objet retiré |
| RG17 | Résiliation : ristourne de la prime nette non courue (dans la limite du payé), sauf sinistre indemnisé et P13 ; commission réduite d'autant ; attestations et commissions d'apporteur dues annulées |
| RG18 | Commission de l'apporteur = sa part de la commission du courtier, payée une fois la prime entièrement encaissée |
| RG19 | Règlement du sinistre après réception de toutes les pièces obligatoires |
| RG20 | Indemnité reçue dans la limite du règlement, reversée dans la limite du reçu ; clôture une fois tout reversé ; retard au-delà de P14 jours signalé |
| RG21 | Réclamation : accusé de réception sous P15 jours, réponse écrite sous P16 jours |
