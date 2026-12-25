# Changelog

## 0.1.0 — 2026-12-23
- Langage de commande (help, ls, get, count, hist, find, new, set, do, run), sortie TSV plafonnée.
- Politiques par module, champs masqués, quota, journal.
- Aperçu des écritures en transaction annulée, confirmation par l'auteur.
- Passerelle MCP JSON-RPC à jetons `osh_` hachés.
- Module 8 : exposition compacte (2 outils) via `ai_tools.set_exposure`.
- Console web `/ai-shell`.

## 0.2.0 — 2026-12-23
- Catalogue extensible (`engine.set_catalog`) : le module 140 y branche tous les modules.
- Verbe `call METHOD chemin`, identifiants UUID, `ref: @…` après lecture ou écriture.
- Commandes groupées, une par ligne (P11 `batch_lines`), aussi par MCP.
- `help` réduit à une ligne de noms de modules.
