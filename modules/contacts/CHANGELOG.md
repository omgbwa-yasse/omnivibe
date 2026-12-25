# Changelog — 9 Contacts / CRM

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## [Non publié]

### Documentation
- `docs/03-configuration.md` (aucun paramètre en MVP, décision justifiée) ; documents renumérotés (04 à 07) selon le skill à 11 étapes.

## [0.2.0] — 2026-11-29

Mise aux normes du skill omni-module-builder (pipeline complet, docs/01 à 05).

### Ajouté
- Dédoublonnage (add-on obligatoire, intégré) : nom normalisé, courriel, chiffres du téléphone ; refus tant que le doublon n'est pas confirmé ; endpoint `duplicates`.
- Fusion de deux fiches : toutes les références (de tout module installé) passent sur la fiche conservée, sans que Contacts importe leur code ; chaîne de fusions gérée.
- Archivage et réactivation (plus de suppression) ; filtres `state`, `tag`, recherche insensible aux accents (nom, courriel, téléphone, ville).
- Droits par poste `contacts.*` ; masquage des données personnelles des personnes physiques (`view_personal_data`).
- Journal d'audit (sans valeur personnelle) ; événements `contact.updated`, `contact.archived`, `contact.restored`, `contact.merged`.
- API DRF + OpenAPI ; écrans de modification, fusion, archivage, historique ; commande `seed_contacts_demo` ; traductions françaises.
- Tests : 48 + 3 parcours web.

### Modifié
- `Contact` hérite de `OmniModel` : **clé primaire UUID**, auteurs.
- Le type (personne / organisation) n'est plus modifiable après création.

### Notes de migration
- **Rupture** : clé UUID ; `0001_initial` régénérée, ainsi que celle de 116 (clé étrangère `Mail.correspondent`). Données de développement recréées par `seed_correspondence_demo`.
- Liste par défaut : fiches actives seulement (`state=all` pour tout voir).

## [0.1.0] — 2026-11-29

Première version : modèle `Contact`, API générique, liste, fiche et création.
