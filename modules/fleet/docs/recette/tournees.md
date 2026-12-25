# Recette — Livraisons et tournées

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| 1 | Créer 3 livraisons pour aujourd'hui | LIV-AAAA-00001 à 00003, en attente | |
| 2 | Créer une tournée avec un véhicule sans assurance | Refus : documents manquants ou expirés | |
| 3 | Chauffeur au permis B sur un camion porteur (C) | Refus : permis non valable | |
| 4 | Tournée valide ; ajouter les 3 livraisons | Le chauffeur est notifié ; livraisons planifiées | |
| 5 | Ajouter une livraison qui dépasse la capacité | Refus : la charge dépasse la capacité | |
| 6 | Le chauffeur part avec un km inférieur au compteur | Refus | |
| 7 | Partir ; livrer sans nom de réceptionnaire | Refus | |
| 8 | Livrer avec nom et signature | Livrée ; empreinte de preuve affichée | |
| 9 | Échec « absent » | Les répartiteurs sont notifiés | |
| 10 | Retour alors qu'une livraison est en route | Refus | |
| 11 | Traiter la dernière, retour avec km | Tournée terminée ; compteur du véhicule mis à jour | |
| 12 | Reprogrammer la livraison en échec | En attente, nouvelle date ; refus au-delà de P05 tentatives | |
| 13 | Ouvrir `/api/v1/fleet/track/{code}` sans être connecté | État et dates, sans nom ni adresse | |
