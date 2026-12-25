# 139 — Guide d'administration

1. **Ouvrir l'accès** : accordez `ai_shell.use_console` aux postes concernés. `ai_shell.view_all` permet de lire le journal de tout le monde ; `ai_shell.manage_tokens` permet de voir et de révoquer les jetons des autres.
2. **Régler les politiques** : Console IA → Politiques. Une ligne par module (`none`, `read`, `write`). Sans ligne, P05 s'applique.
3. **Surveiller** : le tableau de bord donne le nombre de commandes, les erreurs, les écritures confirmées, les jetons actifs. Le journal montre chaque commande.
4. **Brancher un client MCP** : la personne crée son jeton dans la console (panneau « Jeton MCP »), puis déclare dans son client :

```json
{
  "mcpServers": {
    "omni": {
      "url": "https://<votre-serveur>/api/v1/ai_shell/mcp",
      "headers": { "Authorization": "Bearer osh_…" }
    }
  }
}
```

Un jeton `read` n'expose que l'outil `omni`. Un jeton `write` expose aussi `omni_write`. Dans ce cas, **la confirmation repose sur le client MCP** (qui demande l'accord avant chaque appel d'outil) : réservez la portée `write` aux clients qui le font.

5. **Révoquer** : Console IA → Jetons → Révoquer. Un jeton révoqué ou expiré renvoie 401.
