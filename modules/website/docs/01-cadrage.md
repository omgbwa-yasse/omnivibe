# Module 130 Site web / CMS — cadrage, fonctionnalités et configuration

Validé le 27/12/2026 (constructeur par blocs « type WordPress », add-ons reliant le site aux modules, éditeur IA
en temps réel inspiré d'opencode).

## Cadrage
- **Type** : module vertical sans dépendance ; chaque lien vers un autre module est un add-on.
- **Utilisateurs** : webmestre, rédacteur, administrateur ; visiteurs anonymes.
- **Rendu public** : `/s/<adresse>/…` (relais Next.js vers `/api/v1/s/…`), ou par domaine propre
  (`/api/v1/website/host/<domaine>/…`). HTML échappé, sans script, CSP stricte.
- **Hors périmètre v0.1** : éditeur au pixel près, hébergement des noms de domaine, places de marché multi-vendeurs,
  paiement en ligne et espace client (add-ons `website_payments` et `website_portal` prévus, pas encore construits).

## Fonctionnalités
| Code | Fonctionnalité | Règles |
|------|----------------|--------|
| F01 | Créer un site et ses pages de départ (accueil, à propos, contact, menu) — action `starter` | RG01 |
| F02 | Pages hiérarchiques, chemins calculés, langues et traductions, modèles d'affichage, SEO | RG01 |
| F03 | Brouillon et version en ligne séparés ; publication immédiate ou programmée | RG02, RG06 |
| F04 | Aperçu signé du brouillon (`preview_link`) | RG02 |
| F05 | Éditer les blocs : ajouter, modifier (fusion), déplacer, dupliquer, supprimer, tout remplacer ; annuler, restaurer une version | RG03, RG04 |
| F06 | 20 types de blocs de base + blocs des add-ons (`blocks.register`) | RG04 |
| F07 | Thèmes (couleurs, police, arrondis, CSS filtré), couleur du site | RG07 |
| F08 | Blog : articles, catégories, étiquettes, liste des derniers articles | — |
| F09 | Menus d'en-tête et de pied, médiathèque, redirections 301/302, plan du site, robots.txt | RG08 |
| F10 | Visites par jour et par page, sans cookie (R02 `stats`) | RG08 |
| F11 | **Éditeur IA en temps réel** (`/website-editor`) : voir plus bas | — |

Règles : voir l'en-tête de [services.py](../services.py) (RG01 à RG08) et de [blocks.py](../blocks.py).

## Éditeur IA (F11)
Comme le veut le principe « IA native », le module ne contient **aucun code d'IA**. L'écran `/website-editor`
montre trois colonnes : la structure de la page, l'aperçu du brouillon en direct, et la conversation avec
l'assistant (module 8). L'assistant suit la compétence `website-editor` (addons/ai_skills/library) et appelle les
actions du module (`add_block`, `update_block`…) par la passerelle (module 140), avec les droits de l'utilisateur.
Comme dans opencode, deux modes : **appliquer directement** (les modifications du brouillon seulement, jamais la
publication ni un autre module, sont confirmées automatiquement par l'écran) ou **demander** (Accepter / Refuser
pour chaque commande). Chaque modification crée une révision marquée « IA » et peut être annulée.

## Configuration
| Code | Paramètre | Défaut |
|------|-----------|--------|
| P02 | `preview.minutes` — validité d'un lien d'aperçu | 120 |
| P03 | `revisions.keep` — révisions conservées par page | 50 |
| P04 | `editor.ai_auto_apply` — mode « appliquer directement » proposé par défaut | oui |

Contrôles : C01 un site existe (bloquant), C02 chaque site a une page d'accueil publiée.
Valeurs par défaut : 4 thèmes (classique, nature, élégant, sombre) et 4 catégories d'articles.

## Add-ons
| Add-on | Relie à | Ajoute |
|--------|---------|--------|
| `website_forms` | 143 Formulaires | bloc « Formulaire » |
| `website_shop` | Produits, Ventes, Contacts | blocs « Produits », « Panier et commande », « Suivi de commande » ; commandes facturées à la confirmation |
| `website_restaurant` | 61 Restaurant | blocs « Carte » (avec commande à emporter ou livraison envoyée en cuisine) et « Réservation de table » |
| `website_appointments` | 11 Rendez-vous | bloc « Prise de rendez-vous » (créneaux libres, règles du module 11) |
| `website_events` | 59 Événementiel | bloc « Événements et inscriptions » (billets, quotas) |
| `website_marketing` | 24 Marketing | bloc « Newsletter » (consentement daté) |
| `website_payments` | Paiements + Mobile Money | bloc « Don » et « Payer ma commande » ; lien de paiement proposé après chaque commande boutique ou restaurant |
| `website_portal` | Portail client | bloc « Espace client » ; commandes du site payables depuis le portail |
| `website_hotel` | 52 Hôtel | bloc « Réservation de chambre » (disponibilités, prix du séjour) |
| `website_rental` | Location de véhicules + réservation en ligne | bloc « Location de véhicules » (devis par catégorie) |
| `website_real_estate` | Agence immobilière | bloc « Annonces immobilières » + demande de visite (prospect + visite) |
| `website_jobs` | Recrutement | bloc « Offres d'emploi » vers la page carrières |
| `website_trainings` | Centre de formation | bloc « Formations » + inscription (liste d'attente) |
| `website_memberships` | 79 Adhésions | bloc « Adhésion en ligne » (+ paiement de la cotisation) |
| `website_gym` | 58 Salle de sport | bloc « Planning des cours » + réservation (abonnement exigé) |
| `website_travel` | Agence de voyage | bloc « Voyages et forfaits » + demande (dossier de voyage) |
| `website_library` | Bibliothèque | bloc « Catalogue » (OPAC, lecture seule) |
| `website_helpdesk` | Assistance | bloc « Demande d'assistance » (ticket par le compte technique du site) |
| `website_cinema` | 111 Cinéma | bloc « Programme et billetterie » : choix des places, billets du module sans caisse, paiement en ligne ou au guichet, places libérées après le délai P02 (commande `website_cinema_release`) |
| `website_crm` | 142 CRM | réponses des formulaires → pistes |
| `forms_contacts`, `forms_workflows` | 9 Contacts, 16 Workflows | réponse → contact, réponse → circuit |
