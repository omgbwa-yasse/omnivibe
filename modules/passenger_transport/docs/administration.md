# 64 Transport de voyageurs — Guide d'administration

1. **Gares** (cocher « guichet colis » si l'agence reçoit des colis), **lignes** et **arrêts** (ordre et minutes depuis le départ), **tarifs** de chaque segment avec la référence d'homologation. C01 bloquant.
2. **Classes de voyage** et **plans de places**, puis les **bus** (classe, plan, capacité de soute) et leurs **documents** : sans assurance ni contrôle technique valides, le départ est refusé (P25).
3. **Chauffeurs et hôtesses** : catégorie et validité du permis, aptitude médicale.
4. **Horaires-types** (heure, jours 1 à 7, bus habituel) : la tâche quotidienne crée les départs sur P16 jours ; « Générer » le fait tout de suite.
5. **Paramètres** : fermeture des ventes, remboursement, bagages, colis, temps de conduite (à confirmer selon la réglementation du pays), écart de caisse toléré.

Tâche : `python manage.py passenger_transport_daily`. Migration 0002 : agence de vente des billets existants = gare de départ ; suivi des colis reconstitué depuis leur état. Rien n'est supprimé.
