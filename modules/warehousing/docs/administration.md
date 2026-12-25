# 92 Entrepôt pour tiers — Guide d'administration

1. **Entrepôts** (module 19) puis **zones** par entrepôt avec leur condition (ambiant, froid, surgelé, dangereux, vrac, quarantaine).
2. **Types d'emplacement** livrés (rack, étagère, sol, quai) : ajuster capacités et poids maximum.
3. **Emplacements** : code allée-rack-niveau, zone, type ; au moins un quai (C02) pour le rangement guidé.
4. **Contrats** par client : tarifs de stockage par palette-jour, manutention entrée et sortie, minimum mensuel, plafond de responsabilité ; puis **grilles** (par commande, par ligne, surface dédiée, prestations annexes).
5. **Paramètres** : numérotation (P01–P04), durée de vie et tolérance à la réception (P05, P06), préfixe GS1 (P07, C03), inventaires (P08, P09), colis obligatoires (P10), alerte de péremption (P11).
6. **Tâche planifiée** : `python manage.py warehousing_daily` chaque matin (alertes, mise en quarantaine du stock périmé).
