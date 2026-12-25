# Changelog — 81 Omni Studio

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## [0.1.0] — 2026-11-29

Première version, construite avec le skill omni-module-builder (pipeline complet, docs/01 à 07).

### Ajouté
- Modules sans code (codes `x_…`), objets, objets d'extension de fiches natives en lecture seule, champs typés, formules, numérotation.
- Langage borné pour formules et conditions (analyse `ast` par liste blanche : ni attribut, ni indice, ni lambda, ni import).
- Règles « quand… si… alors… » : remplir, refuser, notifier, créer un enregistrement du même module ; 3 niveaux au plus, erreurs journalisées.
- Application générée (liste et formulaire), historique, archivage, masquage des données personnelles, droits `studio.<module>.<objet>.<action>`.
- Paquets `omni-studio-package/1` signés Ed25519 + SHA-256, versionnés (SemVer, licence SPDX), relecture avant publication, installation et mise à jour sans perte de données, duplication.
- Recherche globale et outils de l'assistant IA sur les objets Studio.
- API `/api/v1/studio/…`, écrans `/studio`, `/studio/<module>`, `/studio/apps/<module>/<objet>`, traductions.
- Tests : 21 (services 91 %).

### Corrigé
- Le nom d'accès `objects` masquait le gestionnaire Django ; renommé `object_defs` (migration `0002_object_defs`).

### Sécurité
- Studio ne modifie jamais les modules natifs ; les paquets modifiés ou non signés sont refusés avant toute écriture.
