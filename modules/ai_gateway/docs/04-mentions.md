# 04 — Mentions @IA (v0.2)

Dans la messagerie interne, un espace de travail ou les notes d'une fiche, il suffit d'écrire `@IA …` pour confier une tâche à l'IA. Le pseudonyme est réglable (P07). Les e-mails ne sont pas concernés.

## Règles de gestion
- **RG09** — L'IA agit avec les droits de l'auteur de la mention, jamais avec ceux des autres participants. Il faut `ai_assistant.use` et `ai_shell.use_console`.
- **RG10** — Elle lit les P10 derniers messages ou notes pour avoir le contexte.
- **RG11** — Toute modification attend la confirmation de l'auteur dans son panneau IA. Le fil reçoit un lien `?ai=<conversation>`.
- **RG12** — Si un participant ne peut pas voir un module touché par la réponse, celle-ci est envoyée en privé, par notification.
- **RG13** — Quota de P09 mentions par personne et par jour. Les messages de l'IA elle-même sont ignorés.

## Réglages
| Code | Réglage | Défaut |
|---|---|---|
| P06 | mentions_enabled | oui |
| P07 | mention_handle | IA |
| P08 | mention_sources | chat,workplaces,notes |
| P09 | mention_daily | 30 |
| P10 | context_messages | 15 |
