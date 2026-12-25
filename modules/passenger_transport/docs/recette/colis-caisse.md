# Recette — Colis, caisse, réclamations, maintenance

| # | Scénario | Résultat attendu | OK/KO |
|---|---|---|---|
| CC01 | Colis de 10 kg, valeur 50 000 | 4 000 | |
| CC02 | Colis trop lourd pour la soute | Refus RG07 | |
| CC03 | Remise avec un mauvais code | Refus RG08 | |
| CC04 | Remise d'un colis non payé | Refus RG07 (P26) | |
| CC05 | Remise 5 jours après l'arrivée | 1 000 de frais de garde | |
| CC06 | Suivi du colis | Enregistré, chargé, arrivé, remis | |
| CC07 | Versement avec 1 000 d'écart (tolérance 500) | Validation refusée ; contester puis valider | |
| CC08 | Réclamation sans réponse | « Répondre » refusé | |
| CC09 | Mettre en maintenance un bus qui part dans 3 h | Refus RG19 sauf « forcer » | |
| CC10 | Livraison de l'OR au garage | Bus de nouveau en service | |
