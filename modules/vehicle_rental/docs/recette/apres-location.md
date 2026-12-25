# Recette — Cautions, contraventions, flotte (SD02, SD05, SD06)

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|---|---|---|---|
| AL01 | Caution en suspens | Contravention reçue puis « Restituer » | Refus RG13 | |
| AL02 | Retenue excessive | Retenir plus que la caution | Refus RG13 | |
| AL03 | Restitution automatique | `python manage.py vehicle_rental_daily` à l'échéance | Caution « Restituée » | |
| AL04 | Contravention | Avis pendant une location, « Refacturer » | Facture amende + 5 000 au client | |
| AL05 | Contravention hors location | Avis entre deux locations | Refacturation refusée (RG16) | |
| AL06 | Transfert | Départ puis arrivée (km) | Véhicule dans la nouvelle agence | |
| AL07 | Maintenance | « Maintenance » sur un véhicule | Immobilisation + OR au garage | |
| AL08 | Retour du garage | Livrer l'OR au garage | Immobilisation close, véhicule disponible | |
| AL09 | Sinistre | « Transmettre à l'assureur » sans PV | Refus RG18 | |
| AL10 | Expiration | Réservation en attente depuis 30 h, tâche quotidienne | Réservation annulée | |
| AL11 | Cloisonnement | Ouvrir un véhicule d'une autre entité par l'API | 404 | |
