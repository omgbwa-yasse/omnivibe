# Changelog — 141 Sauvegardes par application

## [0.1.0] — 2026-12-23
- Sauvegarde d'une application pour une entité. L'archive principale contient `schema.sql`, `data.sql`, `data.jsonl` et `manifest.json` ; les fichiers liés sont découpés en archives (P01, 400 Mo).
- Import avec simulation, en restauration (même entité, sauvegarde automatique avant) ou en copie (autre entité, liens recâblés).
- Compatibilité des versions dans le noyau : étapes `UPGRADES` déclarées par les modules ; une sauvegarde plus récente que la version installée est refusée.
- Empreintes SHA-256 vérifiées ; droits `<app>.backup` et `<app>.restore` ; journal d'audit ; purge nocturne (P02).
- Écran « Sauvegarde » dans les paramètres de chaque application. Tests : `modules/backups/tests`.
