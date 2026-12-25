# 137 Espaces de travail — Configuration

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | numbering.pattern | WP-{YYYY}-{SEQ:4} | Code d'un espace |
| P02 | max_members | 50 | Membres au maximum (si l'espace n'a pas de quota propre) |
| P03 | max_storage_mb | 5120 | Stockage par espace (Mo) |
| P04 | invitation_days | 14 | Validité d'une invitation |
| P05 | share_links_enabled | oui | Liens de partage externes autorisés |
| P06 | share_max_days | 30 | Durée maximale d'un lien |
| P07 | auto_archive_days | 30 | Archivage N jours après la fin prévue (0 = jamais) |
| P08 | max_file_mb | 100 | Taille maximale d'un document |
| P09 | lock_hours | 24 | Libération automatique d'un verrou |
| P10 | trash_days | 30 | Durée de la corbeille |

Données installées : 5 catégories (Projet, Équipe, Comité, Partenaires, Formation) et 3 modèles (Projet, Comité,
Équipe) avec leurs dossiers. Contrôle C01 : au moins un modèle actif. Tâche : `workplaces_daily` à 3 h.
