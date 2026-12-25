# Recette — Expéditions et facturation

| # | Scénario | Résultat attendu | OK/KO |
|---|---|---|---|
| 1 | Deux lots (péremptions juin et janvier), commande de 150 | Janvier vidé, 50 restent sur juin | |
| 2 | Commande d'un article d'un autre client | Refus RG05 | |
| 3 | Réservation de 80 sur 100, puis commande de 30 | Refus RG03 | |
| 4 | Prélèvement partiel de 70 sur 80 | Stock 30, réservation libérée | |
| 5 | Commande exigeant 30 jours de vie, lot périmant dans 10 | Refus RG03 | |
| 6 | Vague de deux commandes, clôture avant prélèvement | Refus RG11 | |
| 7 | P10 actif : expédition sans colis | Refus RG15 ; colis avec SSCC valide puis expédition | |
| 8 | Facturation 1er–10 mars (15 palettes-jours à 500, 150 entrées et 100 sorties à 10) | 10 000 | |
| 9 | Même période refacturée | Refus RG07 | |
| 10 | Minimum 50 000, prestation étiquetage 200 × 50 | Relevé : prestations 10 000, complément 40 000 | |
