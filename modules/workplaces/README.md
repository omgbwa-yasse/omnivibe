# 137 Espaces de travail

Espaces collaboratifs pour une équipe, un projet, un comité ou des partenaires : membres et rôles, documents
partagés et versionnés, conversations, forum et actualités, le tout limité aux membres de l'espace.

- Dépendances : aucune.
- Écrans : `/apps/workplaces`. API : `/api/v1/workplaces/...` ; lien public : `/api/v1/workplaces/shared/<jeton>`.
- Tâche planifiée : `python manage.py workplaces_daily` (chaque nuit).
- Tests : `OMNI_ENABLED_MODULES=workplaces python -m pytest modules/workplaces -q`.
- Relation avec 15 Messagerie interne : les conversations sont propres à un espace ; la messagerie instantanée
  d'entreprise reste l'objet du module 15.

Add-on : `addons/workplaces_archives` (versement des documents vers 14 Archivage).

Documentation : `docs/01-cadrage.md`, `docs/02-fonctionnalites.md`, `docs/03-configuration.md`,
`docs/05-etats.md`, `docs/06-classes.md`, `docs/api.md`, `docs/administration.md`, `docs/utilisateur.md`,
`docs/recette/`.
