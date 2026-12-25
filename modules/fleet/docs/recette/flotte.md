# Recette — Flotte

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| 1 | Créer un véhicule « lt 123 ab » | Immatriculation enregistrée « LT 123 AB » ; doublon refusé | |
| 2 | VIN de 5 caractères | Refus | |
| 3 | Plein à 10 100 km puis à 10 500 km (40 L), référence 10 L/100 | Consommation 10 L/100, pas d'anomalie | |
| 4 | Plein suivant à 14 L/100 | Anomalie signalée aux gestionnaires | |
| 5 | Plein avec un km inférieur au compteur | Refus | |
| 6 | Un chauffeur saisit un plein sans tournée ce jour avec ce véhicule | Refus ; autorisé le jour de sa tournée | |
| 7 | Entretien « Vidange » tous les 10 000 km | Échéance calculée ; alerte à moins de 500 km | |
| 8 | Assurance qui expire dans 7 jours ; `fleet_daily` deux fois | Un seul rappel | |
| 9 | Réformer un véhicule avec une tournée prévue | Refus | |
| 10 | Rapport coûts | Carburant, dépenses, sinistres, km et coût au km exacts | |
