# Billets de car en ligne (liaison Transport de voyageurs → Espace client, Paiement mobile)

Page publique : `/reserver/<entité>/voyages`.
- On y trouve les départs prévus dans les P01 jours (14 par défaut), avec les places libres.
- Les ventes ferment P02 minutes avant le départ, selon le réglage du module.
- Le voyageur choisit sa montée et sa descente. La pièce d'identité est demandée si le réglage P10 du module l'exige.
- Une place est tenue (`hold_seat`) le temps du paiement. Une fois payé, le billet est émis au canal « en ligne », sur la même place si la réservation tient encore, sinon sur une place libre du même trajet. Son numéro et son siège sont envoyés au voyageur.
