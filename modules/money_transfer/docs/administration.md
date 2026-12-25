# 98 — Guide d'administration

1. Activer le module et le pack `compliance_aml` ; charger une liste de sanctions (C04).
2. Vérifier les devises livrées, ajuster les plafonds du comptoir de change.
3. Créer le réseau : agences, agents, sous-agents (numéro d'agrément, contrat, part de commission, plafond journalier), puis les correspondants (part des frais, compte de règlement).
4. Créer les corridors (pays, devises, plafonds, modes de paiement, correspondant) et leur grille de frais.
5. Saisir puis publier les cours (droit `publish_rate`) ; un cours publié ne se modifie plus : publier un nouveau cours.
6. Approvisionner les fonds de caisse par une demande approuvée par un tiers ; fixer les seuils d'alerte.
7. Régler P01–P14 (Paramètres) ; planifier `money_transfer_daily` (01:15).
