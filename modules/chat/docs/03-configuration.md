# 15 Messagerie interne — Configuration

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P02 | group_max | 12 | Personnes au plus dans une discussion de groupe |
| P03 | max_length | 8000 | Longueur maximale d'un message |
| P04 | edit_minutes | 15 | Délai pour modifier ou supprimer son message (0 = sans limite) |
| P05 | max_file_mb | 25 | Taille maximale d'un fichier |
| P06 | unit_channels | oui | Un canal par unité d'après l'organigramme |
| P07 | retention_days | 0 | Conservation des messages (0 = sans limite) |
| P08 | broadcast_min | 20 | Seuil au-delà duquel `@canal` est réservé aux administrateurs |
| P09 | poll_seconds | 3 | Fréquence de rafraîchissement de l'écran |

Données installées : le canal public « general » et les canaux d'unité. Contrôle C01 : un canal public actif.
Tâche : `chat_daily` à 3 h 15.
