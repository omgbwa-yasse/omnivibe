# 64 Transport de voyageurs — Configuration

## Paramètres
P01 numéro des billets ; P02 fermeture des ventes (15 min) ; P03 coefficient VIP (1,5) ; P04/P05 remboursement (80 % à 24 h) ; P06–P08 prix des colis ; P09 numéro des colis ; P10 pièce d'identité (oui) ; P11 chauffeur obligatoire (oui) ; P12 réservation de place (30 min) ; P13 conduite journalière (540 min) ; P14 conduite continue (270 min) ; P15 catégories de permis (D, D1, DE) ; P16 horizon des horaires-types (14 j) ; P17/P18 bagages (20 kg, 300/kg) ; P19 écart de caisse toléré (500) ; P20/P21 garde des colis (3 j, 500/j) ; P22 relance colis (30 j) ; P23 délai de réponse aux réclamations (7 j) ; P24 garage (oui) ; P25 documents des bus (oui) ; P26 colis payé avant remise (oui).

## Listes livrées
| Liste | Valeurs |
|---|---|
| Classes de voyage | Standard (1), Classique climatisé (1,2 ; 25 kg), VIP (1,5 ; 30 kg) |
| Types de voyageurs | Adulte, Enfant −50 %, Élève/étudiant −20 %, Senior −30 % (justificatif) |
| Plans de places | Car 70 (2 + 3), Car 50 (2 + 2, places 1 et 2 réservées à l'équipage), Minibus 30 |

## Contrôles
| Code | Contrôle | Bloquant |
|---|---|---|
| C01 | Une ligne avec arrêts et un tarif | Oui |
| C02 | Un bus en service | Oui |
| C03 | Des chauffeurs enregistrés | Non |
| C04 | Bus assurés et contrôlés | Non |

## Tâche planifiée
`passenger_transport_daily` à 4 h 30 : départs des horaires-types, places réservées expirées, colis non retirés, réclamations en retard, permis bientôt expirés.
