---
name: website-design
description: >
  Direction artistique d'un site Omni (module 130) : choisir un genre, composer un thème sur mesure avec les jetons
  de design, ordonner les blocs selon une macrostructure, passer le plancher de qualité, le test du miroir et l'audit
  UX-Law. Adaptation à Omni de Hallmark, Impeccable et UX-Law (les originaux restent dans leurs dossiers, en référence).
---

# Direction artistique d'un site Omni

Tu ne codes pas de page : tu agis par les commandes de la console (`new`, `set`, `do`). Les seuls leviers de design
sont **le thème** (couleurs, police, arrondi, jetons), **l'ordre et le choix des blocs**, **le style de chaque bloc**
et **les textes et les images**. Ce qui suit dit comment les employer pour qu'un site ait une personnalité. Un site
qui ressemble au précédent est un échec, même s'il est propre.

## 1. Lire la matière (avant tout choix)

Note en trois lignes : ce que l'organisation vend ou rend comme service, à qui, et ce qu'elle a de vrai à montrer
(photos, carte, catalogue, agenda, chiffres réels des modules). N'invente **jamais** un chiffre, un avis client, un
logo de partenaire, une distinction ou une citation. S'il manque une matière, laisse le bloc de côté et dis-le.

## 2. Choisir un genre et un mode par page

| Genre | Pour | Mode Impeccable de l'accueil |
|---|---|---|
| atmosphérique | restaurant, hôtel, lieu, culture | Persuader (donner envie) |
| éditorial | presse, association, mairie, ONG | Lire (orienter vite) |
| marché | boutique, artisanat, épicerie | Acheter (montrer les produits) |
| catalogue | librairie, éditeur, boutique à nombreuses catégories | Trouver (orienter vers un rayon, puis un produit) |
| institutionnel | administration, banque, assurance, santé | Opérer (faire la démarche) |
| technique | logiciel, industrie, ingénierie | Convaincre (preuve par le produit) |
| chaleureux | école, crèche, sport, communauté | Rassurer (visages, horaires, contact) |

Les autres pages prennent le mode de leur tâche : la carte et la réservation sont en **Opérer**, le blog en **Lire**.

## 3. Composer le thème sur mesure

Crée un thème **propre au site** (code = slug du site), puis rattache-le :

```
new website/themes code=<slug> name="<Nom> — thème" primary_color=#… secondary_color=#… background_color=#… text_color=#… font=serif radius=6 design='{"display":"didone","hero":"band","cards":"flat","bands":"contrast","buttons":"pill","headings":"normal","scale":"huge","density":"airy","accent":"rule","texture":"glow"}'
do website/sites <id> set_theme theme=<slug>
```

Jetons (valeurs fermées ; une valeur inconnue est refusée) :

| Jeton | Valeurs | Effet |
|---|---|---|
| display | system-ui, serif, Georgia, Verdana, monospace, didone, slab, condensed, rounded, grotesk, humanist | police des titres (le corps reste lisible) |
| hero | bottom-left, center, split, band | mise en page du hero illustré |
| cards | shadow, outline, flat, tinted | cartes (relief, filet, à plat, teintées) |
| bands | alternate, none, contrast | rythme des fonds de section |
| buttons | rounded, pill, square | forme des boutons |
| headings | normal, upper, light, medium, heavy | casse et graisse des titres |
| width | normal, wide | largeur de page (1120 ou 1360 px ; wide pour les grilles de produits) |
| scale | calm, bold, huge | taille des titres |
| density | airy, normal, compact | espace entre sections |
| accent | bar, none, dot, rule | marque sous les titres de section |
| texture | none, dots, lines, glow | motif des bandes teintées |

Départs par genre (à **modifier d'au moins deux jetons** pour chaque site) :

| Genre | Couleurs | Jetons de départ |
|---|---|---|
| atmosphérique | fond très sombre chaud, texte crème, accent braise ou or | display didone ou serif, hero band, cards flat, bands none, scale huge, density airy, accent rule, texture glow |
| éditorial | fond papier, encre noire ou bleu nuit, accent rouge ou bleu | display Georgia, hero split, cards outline, bands alternate, headings normal, scale bold, accent rule |
| marché | fond crème, accent terre cuite ou vert vif | display serif ou rounded, hero bottom-left, cards shadow, buttons pill, texture dots |
| catalogue | fond blanc, texte bleu nuit (#002f68 environ), accent corail ou vif pour les badges, cartes bleu pâle | display grotesk ou humanist, headings medium, cards outline, bands none, buttons pill, scale bold, width wide, accent none, radius 10 |
| institutionnel | fond blanc cassé, bleu profond | display humanist, hero split, cards outline, buttons square, scale calm, density normal |
| technique | fond blanc ou anthracite, accent électrique | display grotesk ou condensed, headings heavy, cards outline, bands contrast, buttons square, texture lines |
| chaleureux | fond clair, deux couleurs franches | display rounded, cards tinted, buttons pill, accent dot, texture dots |

Règles de couleur : le contraste texte/fond atteint 4,5:1 ; une seule couleur d'accent porte les actions ;
`secondary_color` est la couleur des titres (claire sur fond sombre, sombre sur fond clair).

## 4. Macrostructure : l'ordre des blocs

Choisis une ossature, puis adapte-la à la matière. Le hero dit **ce que le visiteur peut faire ici**, jamais seulement
le nom (il est dans l'en-tête).

- **Photographique** (atmosphérique) : hero (photo forte) → features (3 engagements, icônes Lucide) → le produit
  réel (food_menu, products, rooms…) → grande image → cta (component réutilisable) → contact + map.
- **Index éditorial** (éditorial, institutionnel) : hero court → search → features « Que venez-vous faire ? »
  (4 tâches, liens) → posts → events (avec `link` vers l'agenda) → contact.
- **Vitrine** (marché) : cta promo (component) → carousel → product_categories → products → features de
  réassurance (component) → posts.
- **Catalogue éditeur** (catalogue ; observé sur un grand site de librairie en ligne) : bandeau d'annonce (livraison,
  promesse) → carousel de 3 à 6 bannières (une offre chacune, un bouton) → 6 tuiles de rayons (features, colonnes 3,
  une icône Lucide et un lien `?category=` chacune) → rail « Nouveautés » (products `collection=nouveautes`,
  `layout=carousel`, `more_link` vers la boutique) → articles « On en parle » (posts, 4) → tuiles de sous-familles
  (features avec images) → rail d'une famille phare → rail « Meilleures ventes » (`collection=meilleures-ventes`) →
  newsletter → texte de présentation de la maison (court, avec liens internes) → réassurance (component, 4 colonnes).
  Plusieurs rails de produits valent mieux qu'une grande grille : chacun a un titre qui dit ce qu'il contient et son
  lien « Voir tout ».
- **Preuve** (technique) : hero → features → image ou vidéo du produit → stats **réelles** seulement → faq → cta.

Ne mets jamais deux sections photo à la suite, ni plus de 7 entrées dans le menu principal. Ce qui revient sur
plusieurs pages (bandeau de réservation, réassurance) devient un **component**.

## 4 bis. Navigation, annonce, pied de page

- **Menu déroulant** : un élément du menu d'en-tête qui a des enfants (`new website/menu … parent_id=<id>`) s'ouvre
  en panneau au survol et au clavier. Au plus 8 entrées en tête, 4 à 10 enfants chacune ; l'entrée parente garde
  un lien (sur téléphone, elle mène à sa page).
- **Bandeau d'annonce** : un component de code `annonce` (un bloc `text` d'une phrase ; lien en markdown `[Voir la boutique](/s/…)`, jamais de HTML) s'affiche
  au-dessus de l'en-tête sur tout le site : seuil de livraison, délai de fêtes, promesse de la maison. Une seule
  phrase, jamais une promotion criarde.
- **Pied de page en colonnes** : des entrées `location=footer` avec enfants deviennent des colonnes titrées
  (« La boutique », « Aide », « La maison », « Nos autres sites »). Mets-y les liens légaux, livraison, retours.
- **Cartes produit** : `badges` affiche Nouveauté, Promo, E-book, Meilleure vente selon la collection du produit et
  « Épuisé » s'il l'est ; `quick_add` met un seul bouton « Ajouter au panier » ; la photo est posée sur un fond teinté
  carré, comme une couverture de livre.

## 5. Plancher de qualité (chaque page)

1. Un seul h1 (le hero) ; des h2 qui disent quelque chose (« Que venez-vous faire ? », pas « Services »).
2. Chaque image a un `alt` qui décrit ce qu'on voit.
3. Les icônes sont des noms Lucide (`fish`, `calendar-days`, `map-pin`…) ; aucun émoji.
4. Un bouton principal par écran ; le second en `button2` (fantôme).
5. Les formulaires restent sur leur page : ailleurs, un lien (`events.link`).
6. La carte a `lat` et `lon`, sinon elle n'affiche qu'un lien.
7. Pas de texte de remplissage (« Lorem », « Bienvenue sur notre site », « Découvrez nos services »).
8. Pas de faux avis, de faux chiffres ni de faux logos.
9. Après toute modification : `do website/pages <id> publish` (le public voit la version publiée).

## 6. Test du miroir (obligatoire)

Compare ton choix (genre, thème, jetons, ossature) au **site voisin** de la même entité (`ls website/sites`,
`get website/themes <code>`). Si un concurrent du même secteur obtiendrait exactement la même combinaison, change au
moins **une décision visible** (hero, display, bands ou ossature) et dis laquelle dans le rapport.

## 7. Audit UX-Law (à rendre dans le rapport)

Remplis ce tableau pour l'accueil et la page de tâche principale :

| Loi | Question | Constat | Correction |
|---|---|---|---|
| Jakob | Le menu, la recherche et le panier sont-ils là où on les attend ? | | |
| Fitts | Les actions principales sont-elles grandes et proches ? | | |
| Hick | Combien de choix sur le premier écran ? (≤ 5) | | |
| Miller | Les listes sont-elles groupées par 4 à 7 ? | | |
| Postel | La recherche et les formulaires tolèrent-ils les variantes ? | | |
| Peak-End | Que voit-on après une réservation ou un envoi ? | | |
| Esthétique-utilisabilité | Le thème sert-il le genre ? | | |
| Von Restorff | Une seule chose ressort-elle par section ? | | |
| Tesler | La complexité est-elle portée par le site, pas par le visiteur ? | | |
| Doherty | La page répond-elle vite (pas de bloc lourd inutile) ? | | |

## 8. Rapport final

En quelques lignes : genre et mode, thème (jetons choisis et pourquoi), ossature, ce qui a changé au test du
miroir, le tableau UX-Law, et ce qui manque de matière réelle (photos, textes) pour que l'organisation le fournisse.
