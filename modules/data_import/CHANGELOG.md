# Changelog — 123 Import et migration

## [0.1.0] — 2026-11-29

### Ajouté
- Registre d'import dans le noyau (`omni/imports.py`), aides `choice`, `parse_date`, `normalize`.
- Lecture CSV (UTF-8 / Windows-1252, séparateur détecté) et Excel .xlsx (`openpyxl`, nouvelle dépendance).
- Correspondance automatique des colonnes, simulation sans effet, import ligne par ligne, historique et journal.
- Imports Contacts, Tâches, Plan de classement.
- Assistant web en trois étapes et historique (`/imports`).