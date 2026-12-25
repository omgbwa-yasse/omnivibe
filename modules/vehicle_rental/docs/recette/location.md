# Recette — Réservation, départ, retour (SD01, SD03, SD04, SD05)

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|---|---|---|---|
| LO01 | Double réservation | Deux réservations qui se chevauchent sur le seul véhicule | La seconde est refusée (RG01) | |
| LO02 | Saison | Saison 120 % sur 2 jours, location 3 jours en Économique | Location 85 000 | |
| LO03 | Dégressivité | Location de 7 jours en Économique | 157 500 (−10 %) | |
| LO04 | Aller simple interdit | Agences différentes sans trajet autorisé | Refus RG10 | |
| LO05 | Conducteur jeune | Conducteur de 16 ans | Refus RG02 | |
| LO06 | Permis récent | Permis de 6 mois | Refus RG11 (P06 = 2) | |
| LO07 | Conducteur refusé | « Refuser » un conducteur puis un contrat | Refus RG11 avec le motif | |
| LO08 | Départ sans signature | « Ouvrir » sans état des lieux signé | Refus RG05 | |
| LO09 | CT expiré | Contrôle technique expirant avant le retour | Refus RG12 | |
| LO10 | Départ | Ouvrir un contrat complet | Véhicule « Loué », caution « Détenue » | |
| LO11 | Retour | 3 j + 1 h, +700 km, 6/8, rétroviseur 20 000 | 3 jours, 75 000 + 47 000, facture postée | |
| LO12 | Franchise | Rachat partiel, dommage 250 000 | 100 000 refacturés | |
| LO13 | Prolongation | Prolonger jusqu'à une réservation suivante | Refus RG15 | |
