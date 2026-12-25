# 65 Transit / logistique — Guide d'administration

Ordre recommandé :

1. **Référentiels livrés** : vérifier les Incoterms (11), les types de documents et les régimes ; ajuster la liste des documents exigés par régime selon votre douane (contrôle C02).
2. **Compagnies et franchises** : créer chaque compagnie maritime ou aérienne, puis ses franchises par taille (20', 40') pour les surestaries et la détention : jours francs, tarif du premier palier, durée du palier, tarif suivant. Sans franchise, P02 / P03 s'appliquent.
3. **Terminaux** : jours francs et tarif journalier de magasinage par taille (C03).
4. **Tarif SH** : saisir ou importer les lignes tarifaires utilisées (le pack pays peut les fournir).
5. **Paramètres** : numérotation (P01, P05), taxe des prestations (P04), validité des cotations (P06), obligation de provision (P07), alerte de franchise (P08), délai de réserve (P09), facteurs de poids volumétrique (P10, P11).
6. **Tâche planifiée** : `python manage.py freight_forwarding_daily` chaque matin (expiration des cotations, alertes N01).

Les tarifs livrés en démonstration pour Douala sont des exemples : remplacez-les par ceux de vos contrats.
