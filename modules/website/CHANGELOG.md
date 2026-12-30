# Changelog — website

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## Non publié — 2026-12-30

- Add-ons choisis site par site par l'administrateur : `/apps/website/addons`, champ `Site.enabled_addons`, API `GET|POST /website/sites/<id>/addons`. Ils ne s'affichent plus en haut des écrans du module.
- Un add-on désactivé retire ses blocs, ses formulaires et ses messages de commande du site ; rien n'est supprimé.
- `GET /website/blocks?site=<id>` : la bibliothèque de blocs d'un site.
- Les commandes de la boutique et du restaurant, les paiements et les réservations de cinéma s'ouvrent depuis cet écran (leurs pages étaient introuvables).

## [0.1.0] — 2026-12-27

### Première version publiée
- Création d'un site et de ses pages de départ.
- Pages construites par blocs, avec annulation et retour à une version.
- Brouillon séparé de la version en ligne, aperçu et publication programmée.
- Thèmes et menus.
- Blog avec articles et catégories.
