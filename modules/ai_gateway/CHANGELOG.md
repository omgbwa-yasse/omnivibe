# Changelog

## 0.2.0 — 2026-12-23
- Mentions `@IA` dans la messagerie interne (15), les espaces de travail (137) et les notes des fiches (kit vertical) : tâche `MentionJob`, file Celery, contexte des derniers messages (P10), quota par personne (P09).
- L'IA agit avec les droits de l'auteur de la mention ; toute modification attend sa confirmation dans son assistant (lien `?ai=<conversation>`).
- Réponse privée (notification) quand un participant ne voit pas un module touché.
- Réglages P06–P10 ; signal `omni.vertical.note_posted`.

## 0.1.0 — 2026-12-23
- Découverte des routes de tous les modules (Resource, modules sectoriels, ViewSets DRF, APIView, fonctions), champs et paramètres d'actions.
- Branchement sur la console 139 (`engine.set_catalog`), verbe `call`, identifiants UUID.
- Module 8 : historique compact et règles du langage (`ai_tools.set_history_shaper`, `set_system_addendum`).
- Aperçu sans simulation pour les actions à effets externes (P04).
- Panneau de chat latéral, liens `@module/ressource/id`.
