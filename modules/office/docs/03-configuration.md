# 147 Bureau — Configuration

| Code | Clé | Défaut | Limites | Effet |
|---|---|---|---|---|
| P01 | `quota_mb` | 2048 | 10 à 1 048 576 | Place par personne (RG04) |
| P02 | `max_file_mb` | 50 | 1 à 2048 | Taille d'un fichier (RG04) |
| P03 | `trash_days` | 30 | 1 à 365 | Durée de la corbeille (RG08) |
| P04 | `auto_version_minutes` | 10 | 1 à 1440 | Rythme des versions automatiques (RG14) |
| P05 | `max_auto_versions` | 100 | 5 à 1000 | Versions automatiques gardées (RG14) |
| P06 | `links_enabled` | Oui | | Partage par lien (RG11) |
| P07 | `link_max_days` | 30 | 1 à 365 | Durée d'un lien (RG11) |
| P08 | `anonymous_links` | Oui | | Lien ouvert sans compte (RG11) |

Portée : organisation, puis entité. Les paramètres se règlent dans `/settings/office`.

- **Contrôle C01** (non bloquant) : au moins un éditeur est installé.
- **Modèles** : chaque éditeur livre les siens (`defaults.py`, relançable sans doublon ni écrasement). L'administrateur en ajoute dans `/apps/office/templates`.
- **Tâche planifiée** : `office_daily`, chaque nuit à 3 h 30.
