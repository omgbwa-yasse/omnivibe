# Agents programmés (add-on de l'assistant IA)

Une consigne confiée à l'IA (« chaque lundi à 8 h, liste les tâches en retard de mon service ») est exécutée
automatiquement, avec les droits de son propriétaire. Le compte rendu arrive dans une conversation de
l'assistant et en notification. Les actions d'écriture attendent toujours la confirmation du propriétaire.

- Écran : `/assistant/agents` (bouton « Agents programmés » de l'assistant agrandi).
- Tâche planifiée : `manage.py ai_agents_run` toutes les 5 minutes.
- Paramètre P01 : nombre maximal d'agents par personne (10).
- Les agents sont personnels : un collègue ne voit jamais les agents d'un autre.
