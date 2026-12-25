# 8 Assistant IA — Étape 3 : configuration

| Code | Clé | Défaut | Portée | Effet |
|------|-----|--------|--------|-------|
| P01 | `policy.allow_external` | non | organisation, entité | RG03 |
| P02 | `policy.mask_personal_data` | oui | organisation, entité | RG04 |
| P03 | `retention_days` | 90 | organisation, entité | purge `ai_purge` |
| P04 | `quota.user_monthly_tokens` | 500 000 (0 = illimité) | organisation, entité, utilisateur | RG05 |
| P05 | `quota.entity_monthly_cost` | 0 (sans plafond) | organisation, entité | RG05 |
| P06 | `agent.max_steps` | 5 | organisation, entité | RG08 |

- **Liste de valeurs** : profils d'usage (conversation, résumé, rédaction, extraction), livrés par migration et à la création d'une entité.
- **Modèle** : `ai_system_prompt` (moteur de documents 121), adaptable par entité.
- **Contrôles** : C01 (bloquant) au moins un fournisseur actif et testé ; C02 (bloquant) le profil « conversation » a un modèle.
- **Tâche planifiée** : `ai_purge` chaque nuit.

## Ordre de configuration recommandé

1. Ajouter un fournisseur (local recommandé pour commencer), le **tester**.
2. Déclarer ses modèles (cocher « Outils » si le modèle sait appeler des fonctions ; prix pour le suivi des coûts).
3. Choisir le modèle et le modèle de secours de chaque usage.
4. Seulement si nécessaire : autoriser les fournisseurs externes (P01) et régler les quotas.