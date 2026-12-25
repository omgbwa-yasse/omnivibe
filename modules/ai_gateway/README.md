# Module 140 — Passerelle IA (`ai_gateway`)

Relie l'IA à toutes les applications d'Omni sans code dans les modules. Elle découvre les routes, les champs et les actions de chaque module, appelle les vraies vues avec les droits de la personne connectée, et rend les échanges compacts. Le panneau de chat latéral ([components/ai-dock.tsx](../../frontend/src/components/ai-dock.tsx)) affiche les liens vers les résultats.

- Cadrage : [docs/01-cadrage.md](docs/01-cadrage.md)
- Règles : [docs/02-fonctionnalites.md](docs/02-fonctionnalites.md)
- Paramètres : [docs/03-configuration.md](docs/03-configuration.md)
- Tests : `OMNI_ENABLED_MODULES=ai_shell,ai_gateway,tasks,archives,calendar,bakery,documents,notifications,contacts python -m pytest modules/ai_gateway -q`
