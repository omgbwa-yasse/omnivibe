# Add-on 136 « Portail des archives historiques » — Cadrage (v0.1, à valider)

## 1. Récapitulatif

| # | Information | Proposition |
|---|-------------|-------------|
| 1 | Nom | `historical_archives_portal`, add-on facultatif du module 136 |
| 2 | Problème | Les lecteurs doivent venir sur place pour savoir ce que contiennent les fonds et pour demander un document |
| 3 | Objectifs | Catalogue consultable en ligne 24 h/24 ; demandes de communication et de reproduction préparées avant la visite ; zéro donnée non communicable exposée |
| 4 | Utilisateurs | Visiteur anonyme (recherche), lecteur inscrit en ligne (demandes, suivi), agent de salle (file des demandes et des inscriptions) |
| 5 | Requiert | Module 136 seul. Aucun autre module |
| 7 | Contraintes | Seules les unités **publiées** et **communicables** sont visibles ; les fichiers d'une unité non communicable ne sont jamais servis ; données personnelles des lecteurs (125) ; protection contre les abus (limite de requêtes, captcha simple) |
| 9 | Volumes | Jusqu'à 500 000 unités ; quelques milliers de recherches par jour |

## 2. Périmètre MVP

**Partie publique (sans connexion)** — pages Next.js sous `/portail/<entité>`, hors de l'interface d'administration :
- Page d'accueil de l'institution : présentation, horaires, conditions d'accès, fonds mis en avant, actualités.
- Recherche plein texte (cote, intitulé, présentation du contenu, producteur, termes du thésaurus) avec filtres : fonds, niveau, dates, producteur, type de support, « avec fichiers numériques ».
- Fiche d'une unité : éléments ISAD(G) publiés, arborescence (fil d'Ariane, enfants), producteur, indexation, supports, date de communicabilité.
- Visionneuse des copies de consultation (images, PDF, audio, vidéo) des unités communicables ; téléchargement selon un paramètre.
- Pages des producteurs (ISAAR) et parcours par thème (thésaurus).

**Espace lecteur (compte en ligne)** :
- Pré-inscription en ligne (identité, catégorie, sujet de recherche, acceptation du règlement) → validée par l'agent, qui contrôle la pièce d'identité à la première visite ; crée la carte `Reader` du module 136.
- Panier de documents → demande de communication pour une date de visite (mêmes règles RG22/RG23 que la salle de lecture) ; demande de dérogation motivée pour une unité non communicable.
- Commande de reproduction (montant affiché, paiement sur place ; paiement en ligne hors MVP).
- Suivi de ses demandes et historique.

**Back-office** (écrans génériques du module 136) :
- File des pré-inscriptions et des demandes en ligne, réponses envoyées par notification.
- Pages et actualités du portail, fonds mis en avant, réglages.
- Journal des recherches (termes, nombre de résultats) pour améliorer l'indexation.

## 3. Hors MVP

Paiement en ligne des reproductions (requiert 28 Paiements), moissonnage OAI-PMH complet (le module expose déjà l'export Dublin Core), transcription collaborative, IIIF, réservation de places en salle.

## 4. Choix techniques

- API publique en lecture seule sous `/api/v1/portal/<entité>/…`, sans jeton, filtrée sur « publié + communicable » au niveau des requêtes (jamais seulement à l'affichage) ; limite de requêtes par IP.
- Comptes lecteurs distincts des utilisateurs internes (pas d'accès à l'ERP) : jeton à durée limitée, mot de passe haché.
- Activation par entité (paramètre), le portail est fermé par défaut.

## 5. Points à trancher

- P-A. Téléchargement des fichiers communicables : autorisé par défaut, ou consultation seule ?
- P-B. Pré-inscription en ligne : la carte n'est-elle active qu'après le passage en salle (proposé), ou dès la validation en ligne ?
- P-C. URL du portail : `/portail/<entité>` dans l'application Next.js actuelle (proposé), ou un domaine séparé ?
