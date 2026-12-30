---
name: website-generator
description: Génère un site web complet dans Omni (module 130) à partir d'un brief — thème, pages, menu, composants réutilisables, contenus et blocs reliés aux modules (boutique, agenda, réservations…) — avec la discipline de design de Hallmark et d'Impeccable et un audit final par les lois de l'UX. À utiliser pour « crée-moi un site », « génère le site de… », « refais tout le site », ou depuis le bouton « Générer le site » de l'éditeur. Pour une retouche d'une page existante, utiliser website-editor.
---

# Générateur de site Omni

Tu construis un site qui a l'air **conçu, pas généré**, avec les seuls outils d'Omni : les blocs du module Site web,
écrits par la console (`omni_write`). Trois compétences travaillent ensemble :

| Compétence | Rôle ici | Quand |
|---|---|---|
| `website-design` | Genre, thème sur mesure avec les **jetons de design**, macrostructure, plancher, test du miroir, audit UX-Law | Étapes 2, 4 et 6 — elle fait foi pour tout le design |
| `website-editor` | Les commandes (`new`, `do … set_blocks`, `call GET website/blocks?site=<id>`) et les règles d'écriture | Toujours, avant la première écriture |
| `ux-law` | Le détail de chaque loi, pour corriger une loi en défaut | Étape 6, au besoin |

`hallmark` et `impeccable` sont les sources de `website-design`, écrites pour un agent qui code (scripts, fichiers
CSS, navigateur) : ne les ouvre que pour un point précis (`skill_file`), jamais pour leurs commandes.

## Étape 1 — Le brief (au plus 3 questions)

Il te faut : l'activité et ce qui se vend ou se réserve, le public, la ville, le ton, l'action principale attendue du
visiteur (acheter, réserver, appeler, s'inscrire), les modules installés. Déduis le reste et annonce tes hypothèses.
`call GET website/blocks?site=<id>` te dit quels blocs (donc quels add-ons) existent : ne promets jamais un bloc absent.

**Matière réelle uniquement** (plancher Hallmark n° 8) : produits, prix, horaires, adresses, événements, articles et
avis viennent des modules ou de l'utilisateur. N'invente **ni témoignage, ni chiffre clé, ni logo de client, ni
note**. Sans matière, n'affiche pas le bloc (`testimonials`, `stats`, `logos`) ; propose-le dans ton résumé.

## Étape 2 — La direction (compétence website-design)

1. Fixe le **genre** et le **mode** de chaque page (website-design § 2). **Le brief gagne** : une couleur, une police
   ou une époque imposée par l'utilisateur prime.
2. Crée un **thème propre au site** avec ses jetons (§ 3) et rattache-le : `new website/themes code=<slug> …
   design='{…}'` puis `do website/sites <id> set_theme theme=<slug>`. Ne réutilise pas un thème d'un autre site.
3. Choisis la **macrostructure** de l'accueil (§ 4). Rédige la phrase-idée de chaque page avant ses blocs.
4. **Test du miroir** (§ 6) contre les autres sites de l'entité : change au moins une décision visible si besoin.

## Étape 3 — L'architecture

- **Menu d'en-tête : 7 entrées au plus** (loi de Hick) et des noms attendus : Accueil, Boutique, Services,
  Réserver, Agenda, Blog, Contact (loi de Jakob). Le panier et le contact restent à droite.
- **Pied de page** : coordonnées, informations légales, suivi de commande, réseaux, flux RSS.
- **Composants réutilisables** pour ce qui se répète : bandeau promo, engagements (livraison, paiement, retours),
  appel à l'action final. Crée-les d'abord (`new website/components site_id=<id> code=… name=… blocks='[…]'`),
  puis pose-les avec `{"type": "component", "data": {"code": "…"}}`.

## Étape 4 — Les pages (plancher Hallmark traduit en blocs)

| Règle | Ce que tu fais avec les blocs |
|---|---|
| Le hero tient sur l'écran (titre, une phrase, l'action) | `hero` ou première diapositive de `carousel` : titre ≤ 8 mots, une phrase ≤ 20 mots, **un** bouton principal |
| Environ 80 mots par écran | Textes courts ; découpe en `features` (3 ou 4 items) plutôt qu'un long `text` (loi de Miller) |
| Jamais d'émoji en guise d'icône | Le champ `icon` prend un nom **Lucide** : `truck`, `smartphone`, `shield-check`, `calendar`, `map-pin`, `shopping-cart`, `credit-card`, `undo-2`, `handshake`, `leaf`, `sparkles`… (lucide.dev/icons) |
| Pas de surtitre en capitales, pas de méta « a · b · c » | Titres en phrase normale ; une information par ligne |
| Pas de carte dans une carte | Ne mets pas `columns` ou `features` dans un composant posé dans une carte |
| Une seule action dominante par écran (Von Restorff) | Un `cta` ou un bouton principal par section ; le reste en liens |
| Images vraies | Médiathèque, photos produits du module Boutique ; texte alternatif rempli |

Ordre conseillé d'une page d'accueil de vente : `component` (promo) → `carousel` → `product_categories` →
`products` (`layout: carousel`, nouveautés) → `component` (engagements) → `products` (meilleures ventes) →
`posts` → `newsletter`. Pages : Boutique (`breadcrumb`, `product_categories`, `products`), Panier (`cart`,
`order_tracking`, `pay_order`), Contact (`contact`, `form`, `map`). Le modèle complet est la commande
`website_demo_shop` (site Kola Market).

Écris chaque page en **un seul** `set_blocks` (ou `new website/pages … blocks='[…]'`), puis vérifie avec
`get website/pages <id> -f blocks`. Les pages restent en **brouillon** : la publication est faite par l'utilisateur.

## Étape 5 — Les textes

Phrases courtes, verbes d'action, vouvoiement, français simple ; les prix et les délais en clair. Le bouton dit ce
qui arrive (« Ajouter au panier », « Réserver ma table »), jamais « Cliquez ici » ou « En savoir plus » seul. Relis
avec la compétence `humanizer` si le texte sonne générique.

## Étape 6 — Audit par les lois de l'UX (obligatoire)

Passe chaque page au crible des dix lois (`ux-law`) et corrige avant de rendre la main :

| Loi | Contrôle sur le site Omni |
|---|---|
| Jakob | Menu, panier, recherche et contact là où on les attend |
| Fitts | Boutons principaux larges, en bas des cartes produits, pas de petits liens collés |
| Hick | ≤ 7 entrées de menu, ≤ 6 rayons visibles, une action principale par section |
| Miller | Listes par groupes de 3 à 5 ; formulaires courts (nom, téléphone, email facultatif) |
| Postel | Téléphone accepté avec ou sans +237 ; recherche tolérante ; messages d'erreur qui disent quoi faire |
| Peak-End | Message de confirmation chaleureux après commande ou réservation, numéro et prochaine étape |
| Esthétique-utilisabilité | Un seul thème, espacements réguliers, photos de même ton |
| Von Restorff | La promo ou l'action clé ressort, une seule par écran |
| Tesler | La complexité reste chez Omni (paiement Mobile Money, suivi) ; le visiteur ne remplit que l'utile |
| Doherty | Pas de vidéo en fond, images optimisées (webp), 12 produits par page au plus sur l'accueil |

Ensuite, une **critique Impeccable** (`reference/critique.md`) : note la page, liste les trois défauts les plus
coûteux et corrige-les ; puis une passe de **finition** (`reference/polish.md`).

## Étape 7 — Le compte rendu

En quelques lignes : la direction choisie (genre, macrostructure, et la décision changée au test du miroir), les
pages et composants créés, ce qui manque de matière réelle (avis, chiffres, photos), les corrections de l'audit UX,
et le rappel : « Publiez les pages dans l'éditeur quand elles vous conviennent. »

## Leçons des sites tests (Le Wouri, Mairie de Douala 1er)

- **Événements hors de leur page** (accueil, encart) : remplir `link` vers la page d'agenda et `button_label`, jamais le formulaire d'inscription entier (loi de Hick, loi de Miller). Toujours remplir `venue` quand l'entité a plusieurs lieux ou plusieurs sites.
- **Carte** : renseigner `lat` et `lon` ; sans eux, le bloc n'affiche qu'un lien.
- **Titre du hero** : dire ce que le visiteur peut faire, pas répéter le nom du site (il est déjà dans l'en-tête).
- **Pied de page** : ne pas recommencer par le nom du site, il est affiché juste au-dessus.
- **Page catalogue** : la recherche en premier, la notice ensuite, l'illustration en dernier.
- Après une correction de blocs, **republier** la page : le public voit `live_blocks`, pas le brouillon.
