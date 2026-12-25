# 15 Messagerie interne

Messagerie instantanée de l'entité : canaux publics, privés, d'annonces et un canal par unité tenu à jour d'après
l'organigramme ; discussions directes et de groupe ; fils de réponses, réactions, mentions, épingles, messages
enregistrés, fichiers ; statut de présence ; modération journalisée et durée de conservation.

- Dépendances : aucune. Avec 5 Notifications activé, les mentions et les messages directs y sont signalés.
- Écran de discussion : `/chat` (rafraîchi toutes les 3 s quand il est affiché, 20 s en arrière-plan).
  Administration : `/apps/chat`. API : `/api/v1/chat/...` (voir `docs/api.md`).
- Tâche planifiée : `python manage.py chat_daily` (conservation, canaux d'unité).
- Tests : `OMNI_ENABLED_MODULES=chat,notifications python -m pytest modules/chat -q`.
- Différence avec 137 : les conversations d'un espace de travail restent dans l'espace ; le 15 couvre toute l'entité.

Documentation : `docs/01-cadrage.md`, `docs/02-fonctionnalites.md`, `docs/03-configuration.md`,
`docs/05-etats.md`, `docs/06-classes.md`, `docs/api.md`, `docs/administration.md`, `docs/utilisateur.md`,
`docs/recette/`.
