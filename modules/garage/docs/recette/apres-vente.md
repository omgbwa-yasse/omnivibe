# Recette — Qualité, livraison et après-vente (SD05 à SD07)

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|---|---|---|---|
| AV01 | Livraison sans contrôle | « Livrer » un OR terminé sans contrôle | Refus (RG14) | |
| AV02 | Contrôle par le mécanicien | Le mécanicien de l'OR fait le contrôle | Refus (P10) | |
| AV03 | Contrôle en échec | Chef d'atelier, résultat non conforme | OR renvoyé à l'atelier avec la remarque | |
| AV04 | Livraison | Contrôle réussi puis « Livrer » | Facture créée, garanties enregistrées | |
| AV05 | Courtoisie non rendue | Livrer avec un prêt en cours | Refus (RG15) | |
| AV06 | Jours de courtoisie | Retour après 5 jours (3 offerts) | 2 jours facturés sur l'OR | |
| AV07 | Retour hors garantie | Déclaration après la fin de garantie | Refus (RG16) | |
| AV08 | Retour sous garantie | Accepter une déclaration valide | OR gratuit d'origine « Retour sous garantie » | |
| AV09 | Rappels | `python manage.py garage_daily` deux fois | Un seul rappel par échéance | |
| AV10 | Campagne | Créer une campagne Toyota Corolla 2015–2019, « Scanner » | Les véhicules concernés sont listés ; la réception les signale | |
| AV11 | Cloisonnement | Ouvrir un OR d'une autre entité par l'API | 404 | |
