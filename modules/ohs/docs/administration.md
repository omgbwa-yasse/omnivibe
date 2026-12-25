# SST — Guide d'administration

1. Activer le module (`ohs` dans `OMNI_ENABLED_MODULES`) : il requiert Dossiers RH et Tâches.
2. Configuration → « Installer les valeurs par défaut » (catégories, EPI, grilles, types de permis).
3. Créer les sites, puis leurs zones (unités de travail).
4. Attribuer les postes : Responsable HSE (`hse_manager`), Chef de site (`site_manager`), Administrateur SST (`ohs_admin`) ; donner `ohs.declare` à tous les salariés (poste `employee`).
5. **Confirmer le délai légal de déclaration** (P04) pour le pays, puis cocher P05. La valeur livrée (72 h) est à vérifier auprès de la CNPS ou d'un juriste.
6. Vérifier que les codes d'habilitation des types de permis existent dans le module Formation.
7. Planifier `python manage.py ohs_daily` chaque jour (alertes, expiration des permis).

Les heures travaillées des indicateurs sont estimées : salariés présents × P09 × mois écoulés. Elles ne viennent pas encore du module Présences.
