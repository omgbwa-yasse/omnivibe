# 64 Transport de voyageurs — Cadrage (v0.2)

Cadrage du groupe validé le 22/12/2026 (`docs/groupe-transport.md`).

| # | Information | Décision |
|---|---|---|
| 1 | Module | 64 Transport de voyageurs (`passenger_transport`) |
| 2 | Type | Module vertical (Transport et logistique) |
| 3 | Problème | Surréservation, caisses d'agence non rapprochées, colis égarés, départs sans chauffeur en règle |
| 3b | Objectifs | Aucune place vendue deux fois (RG01) ; manifeste complet avant départ (R01) ; écart de caisse par agence et par jour (RG15, R04) ; colis suivis à chaque étape |
| 4 | Utilisateurs | Guichetier, agent colis, chef d'agence, chef de quai (embarquement), chauffeur, hôtesse, administrateur ; voyageur et expéditeur (portail via `passenger_online`) |
| 5 | Requiert | 9 Contacts, 17 Ventes, 20 Caisse |
| 5b | Facultatif | 49 Garage (bus en maintenance) |
| 6 | Add-ons | `passenger_online` (vente en ligne, billet électronique), `passenger_fleet` (télématique) |
| 7 | Contraintes | Liste des passagers et de l'équipage exigée au contrôle routier ; tarifs homologués ; temps de conduite (valeurs en paramètres, à confirmer par pays) ; poids des bagages et colis ; pièce d'identité du voyageur (paramètre) ; données personnelles (125) |
| 8 | Périmètre v0.2 | Gares, lignes, arrêts, tarifs homologués, horaires-types et génération des départs ; classes, plans de places, bus et documents ; équipages et temps de conduite ; vente par segment, places réservées, types de voyageurs ; embarquement par scan ; manifeste ; bagages ; colis avec code de retrait, suivi et frais de garde ; versements d'agence ; réclamations ; incidents et frais de voyage ; lien garage ; rapports R01–R05 |
| 8b | Hors périmètre | Vente en ligne (add-on), yield management, correspondances entre lignes |
| 9 | Volumes | 50 à 2 000 billets par jour et par agence |

## Points ouverts (sans blocage)
- VERIFY : durées de conduite (P13 = 9 h par jour, P14 = 4 h 30 continues) : valeurs européennes par défaut, à confirmer par le pack pays.
