# Recette — Atelier (SD03 à SD05)

Données de départ : démo (`python manage.py seed_transport_demo`) ou entité vierge avec les valeurs par défaut.

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|---|---|---|---|
| AT01 | Rendez-vous en conflit | Deux rendez-vous sur le même pont qui se chevauchent | Le second est refusé (RG19) | |
| AT02 | Arrivée | « Arrivé » sur un rendez-vous, kilométrage 90 000 | Un OR numéroté est créé avec la demande | |
| AT03 | Réception | « Réception » avec dommages et signataire | État des lieux daté et signé | |
| AT04 | Barème | Ajouter « Vidange » | Ligne de main-d'œuvre 0,8 h au taux mécanique | |
| AT05 | Seuil de devis | OR > 50 000, « Démarrer » | Refus : devis à faire accepter (RG03) | |
| AT06 | Devis versionné | « Devis », puis « Nouveau devis » | v1 remplacée, v2 envoyée | |
| AT07 | Dépassement | Travaux > devis accepté + 10 %, « Terminer » | Refus (RG09) jusqu'à l'accord d'une nouvelle version | |
| AT08 | Pointage | Pointer deux opérations avec le même mécanicien | La seconde est refusée (RG10) | |
| AT09 | Pont occupé | Démarrer deux OR sur le même pont | Le second est refusé (RG11) | |
| AT10 | Pièce manquante | Pièces habituelles d'une opération avec une pièce hors stock | Demande créée ; « En attente » puis reprise à la réception | |
| AT11 | Sous-traitance | Coût 40 000 sans prix, « Retour » | Ligne de 46 000 (marge 15 %) | |
| AT12 | Fin des travaux | « Terminer » | Pièces sorties du stock, prochaine révision calculée | |
