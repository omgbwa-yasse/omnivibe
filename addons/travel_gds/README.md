# Vols (Amadeus)

Recherche et réservation des vols depuis le dossier client du module 60.

- Le vol réservé devient une prestation « vol » du dossier avec son PNR : coût Amadeus, prix de vente avec les frais d'agence (P03), fournisseur P04.
- Annulation possible tant que le dossier est en devis : la commande est annulée chez Amadeus et la prestation retirée.
- Fournisseur `amadeus` : API REST Amadeus for Developers (`OMNI_AMADEUS_CLIENT_ID`, `OMNI_AMADEUS_CLIENT_SECRET`, environnement de test par défaut). Écrit d'après la documentation publique, non essayé avec de vraies clés.
- L'API réserve, elle n'émet pas le billet : l'émission reste chez le consolidateur. Vérifiez auprès d'Amadeus que l'offre en libre-service est toujours ouverte ; sinon, il faut un contrat Amadeus Enterprise.
