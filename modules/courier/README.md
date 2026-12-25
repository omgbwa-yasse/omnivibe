# 93 Coursier / livraison à la demande (`courier`)

Courses à la demande et tournées : zones et tarifs, niveaux de service, marchands, livreurs (documents, plafond d'espèces, rémunération), arrêts multiples, affectation au plus proche, suivi en direct, preuve de livraison, contre-remboursement (module 28) et remises d'espèces, incidents, notes, effacement des données des destinataires.

- Dépendances : contacts (9), paiements (28).
- Configuration : `docs/administration.md` ; contrôles C01–C03.
- Tâche planifiée : `python manage.py courier_daily`.
