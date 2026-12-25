# 15 Messagerie interne — Guide d'administration

- **Droits** : `chat.view_channel` pour utiliser la messagerie ; `chat.manage_channels` pour créer des canaux
  d'annonces ; `chat.moderate` pour masquer un message, consulter le journal de modération et exporter un canal.
  Les canaux privés et les discussions restent inaccessibles à tous ces rôles s'ils n'en sont pas membres.
- **Canaux d'unité** : créés et tenus à jour automatiquement ; désactivez-les avec P06.
- **Conservation** : fixez P07 selon votre politique (par exemple 730 jours). Épinglez ce qui doit rester.
- **Modération** : *Messages › action « Masquer »* avec un motif ; *Journal de modération* pour la trace ;
  *Canaux › action « Exporter »* pour une procédure (journalisé).
- **Planification** : `python manage.py chat_daily` chaque nuit.
