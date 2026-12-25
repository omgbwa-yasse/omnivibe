# Changelog — 12 Tâches

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## [Non publié]

### Documentation
- `docs/03-configuration.md` (aucun paramètre en MVP, décision justifiée) ; documents renumérotés (04 à 07) selon le skill à 11 étapes.

## [0.1.0] — 2026-11-29

Première version, construite avec le skill omni-module-builder (pipeline complet, docs/01 à 05).

### Ajouté
- Tâches (`OmniModel`, UUID) : intitulé, description, personne et/ou unité, échéance, priorité, sous-tâches (un niveau), origine textuelle vers un objet d'un autre module.
- Transitions : prendre en charge, terminer (après les sous-tâches), annuler (motif, sous-tâches annulées avec), rouvrir ; affecter, modifier. Pas de suppression.
- Droits `tasks.*` + rôles de l'affecté et de l'auteur ; prise d'une tâche d'unité non affectée.
- API DRF + OpenAPI, `allowed_actions` sur chaque ligne (droits en cache par requête), `assignees` ; noyau : `entity_members`.
- Écrans : Mes tâches / Mon unité / Toutes, liste et tableau, fiche, création, sous-tâche, modification ; lien « Tâche de traitement » sur la fiche courrier.
- Journal, événements après commit, traductions, `seed_tasks_demo`.
- Tests : 49 + 3 parcours web.
