# Omni — Analyse UX des modules   et plan d’amélioration

23 déc. 2026 · @Omgbwa Yasse

## Objet et périmètre

Omni reprend les conventions d’interface d’  pour que ses écrans métier se ressemblent tous et soient familiers aux utilisateurs d’ERP.   sert de référence pour une raison simple : c’est l’ERP modulaire le plus répandu chez nos utilisateurs cibles, et ses conventions sont stables depuis la version 14.

Le document couvre les écrans génériques des modules sectoriels, c’est-à-dire la page d’accueil `/apps`, les écrans `/apps/<module>` (listes, fiches, actions, tableaux de bord) générés par le kit vertical, et le portail public des archives historiques. Les écrans transversaux (courrier, comptabilité) gardent leur propre interface mais suivront les mêmes composants au fil des lots.

Les constats sur   viennent de la connaissance du produit (versions 16 à 18), sans consultation de pages en ligne pour ce document.

## Les patterns UX d’ 

  tient sur une grammaire unique : chaque module combine les mêmes vues, la même barre de contrôle et la même fiche. L’utilisateur qui connaît un module sait déjà se servir des autres.

| Pattern | Ce qu’  fait | Ce que l’utilisateur y gagne |
| --- | --- | --- |
| Vues multiples | Liste, kanban, formulaire, calendrier, pivot, graphique, carte, activité ; bascule par icônes en haut à droite | Le même jeu de données se lit selon la tâche (traiter, planifier, analyser) |
| Barre de contrôle | Fil d’Ariane à gauche, bouton Nouveau, recherche au centre, sélecteur de vue et pagination à droite | Les commandes sont toujours au même endroit |
| Recherche à facettes | Saisie libre qui propose « Rechercher X dans : nom, référence… » ; facettes Filtres, Regrouper par, Favoris ; filtres enregistrés | On filtre sans formulaire et on retrouve ses vues |
| Barre de statut | Pastilles des étapes du workflow en haut de la fiche, boutons d’action à gauche, étape courante surlignée | L’état et la prochaine action se voient d’un coup d’œil |
| Smart buttons | Compteurs cliquables en haut de la fiche (3 factures, 12 documents) | On navigue vers les éléments liés sans menu |
| Fiche « feuille » | Formulaire centré, titre en grand, champs en deux colonnes, onglets pour les détails, lignes éditables dans la fiche | La fiche se lit comme un document papier |
| Chatter | Fil sous ou à droite de la fiche : messages, notes, historique des changements, activités planifiées, pièces jointes | Tout le contexte d’un dossier est au même endroit |
| Enregistrement implicite | Autosave en quittant la fiche, indicateur de modification, bouton Annuler | Moins de clics, pas de perte de saisie |
| Édition en liste | Modification directe des cellules, sélection multiple et actions groupées | Les traitements de masse vont vite |
| Kanban | Colonnes par étape, glisser-déposer, cartes avec avatar, priorité étoile, étiquettes de couleur, création rapide | Le flux de travail se pilote visuellement |
| Activités | Tâches planifiées sur un enregistrement, couleur selon l’échéance, vue activité transversale | Rien ne se perd entre deux personnes |
| États vides | Illustration, phrase d’aide et bouton de création quand la liste est vide | Le premier usage est guidé |
| Notifications | Bandeaux discrets en haut à droite, messages d’erreur métier en dialogue | Le retour est immédiat sans casser le travail |
| Tableaux de bord | Pivot et graphiques sur les mêmes filtres que la liste, ajoutables au tableau de bord personnel | L’analyse part de la liste qu’on regarde |
| Raccourcis clavier | Alt pour révéler les raccourcis, palette de commandes Ctrl+K | Les utilisateurs réguliers vont plus vite |

Trois choix d’  sont moins réussis et ne sont pas à reprendre : la densité des menus de configuration, les boutons d’action trop nombreux sur certaines fiches, et l’accessibilité inégale (contrastes faibles, navigation au clavier incomplète dans le kanban).

## État actuel des écrans Omni

Les écrans des modules sectoriels reprennent déjà la barre de contrôle, le fil d’Ariane et la barre de statut d’ . Ils n’ont en revanche qu’une seule vue (la liste), une recherche sur un seul champ et aucun historique visible sur la fiche.

| Élément | Omni aujourd’hui | Écart avec   |
| --- | --- | --- |
| Barre de contrôle | `ControlPanel` avec fil d’Ariane et favoris | Pas de sélecteur de vue ni de pagination dans la barre |
| Vues | Liste seule (25 lignes, tri par identifiant décroissant) | Pas de kanban, calendrier, pivot ni graphique |
| Recherche | Un champ texte sur un seul champ, bouton Rechercher, puces de filtre par état | Pas de facettes, de regroupement, de filtres enregistrés ni de recherche multi-champs |
| Liste | Colonnes déduites du schéma, lien vers la fiche | Pas de tri par colonne, de sélection multiple, d’actions groupées ni d’édition en ligne |
| Création | Formulaire dans une fenêtre de dialogue | Pas de création rapide en kanban ni de création depuis un champ de relation |
| Fiche | Barre de statut, boutons d’action, champs en deux colonnes, tableaux des enfants | Pas de titre en grand, d’onglets, de smart buttons ni de mode édition dans la fiche |
| Historique | Journal d’audit côté serveur, invisible sur la fiche | Pas de chatter (messages, notes, historique, pièces jointes) |
| Activités | Aucune sur les fiches sectorielles | Pas de tâches planifiées ni d’échéances par enregistrement |
| États vides | `EmptyState` avec un titre | Pas de phrase d’aide ni de bouton de création |
| Tableau de bord | Indicateurs par module (`ModuleDashboardView`) | Pas de lien entre un indicateur et la liste filtrée |
| Accueil | Grille d’applications par secteur, épinglage dans la barre | Proche d’  ; les modules non chargés restent grisés sans explication (« Bientôt ») |
| Portail public | Recherche, notices, espace lecteur | Conforme à un portail   ; à harmoniser avec la charte des écrans internes |

Le constat vaut pour les 69 modules verticaux : ils partagent les mêmes trois pages génériques, donc chaque amélioration de ces pages profite à tous les modules en une fois.

## Recommandations

La priorité va à la liste et à la fiche, qui portent l’essentiel du travail quotidien. Les vues d’analyse et les raccourcis viennent ensuite.

| Priorité | Recommandation | Décision |
| --- | --- | --- |
| 1 | Recherche à facettes : saisie libre sur tous les champs texte, facettes Filtres et Regrouper par, puces de filtre supprimables | Adopter |
| 1 | Liste triable par colonne, sélection multiple et actions groupées (lancer une action de workflow, exporter en CSV, supprimer) | Adopter |
| 1 | Fiche feuille : titre en grand, référence et statut en tête, champs groupés par section, onglets quand il y a plus de 12 champs | Adopter |
| 1 | Chatter sur la fiche : historique des changements tiré du journal d’audit, notes internes, pièces jointes | Adopter |
| 1 | État vide avec une phrase d’aide et le bouton de création | Adopter |
| 2 | Smart buttons : compteurs des enfants en tête de fiche, avec saut vers leur tableau | Adopter |
| 2 | Vue kanban par statut pour les ressources qui ont un workflow, déplacement de carte = action de workflow | Adapter : refuser le dépôt quand la transition n’existe pas ou n’est pas permise |
| 2 | Indicateurs du tableau de bord cliquables vers la liste filtrée | Adopter |
| 2 | Sélecteur de vue et pagination dans la barre de contrôle | Adopter |
| 3 | Vue calendrier pour les ressources datées (rendez-vous, réservations, prêts) | Adopter |
| 3 | Vue graphique et tableau croisé sur les filtres de la liste | Adapter : groupement et somme simples, pas de pivot complet |
| 3 | Filtres enregistrés en favoris | Adopter |
| 3 | Palette de commandes Ctrl+K et raccourcis (N nouveau, / recherche) | Adopter |
| 3 | Accueil : badge « Non installé » au lieu de « Bientôt », avec une info-bulle qui explique | Adapter |
| — | Enregistrement implicite en quittant la fiche | Éviter : un ERP métier garde l’enregistrement explicite et la validation des règles |
| — | Menus de configuration denses | Éviter : les paramètres restent groupés par module avec leur code (P01…) |

Toutes ces recommandations doivent respecter le niveau AA du WCAG 2.1 (contrastes, navigation au clavier dans le kanban et les facettes, libellés d’accessibilité), là où   est en retrait.

## Plan de mise en œuvre

Le travail tient en trois lots, chacun livrable seul. Le lot 1 change les trois pages génériques et le schéma `/_schema` du kit vertical ; il touche donc tous les modules sectoriels à la fois.

| Lot | Contenu | Fichiers touchés | Critères d’acceptation |
| --- | --- | --- | --- |
| 1 — Liste et fiche | Recherche à facettes, tri par colonne, sélection multiple et actions groupées, export CSV, fiche feuille avec onglets, chatter (historique, notes, pièces jointes), états vides guidés | `app/apps/[module]/[resource]/page.tsx`, `[id]/page.tsx`, nouveaux composants `SearchFacets`, `Chatter`, `BulkBar` ; `omni/vertical.py` (champs cherchables, ordre de tri, historique d’audit par enregistrement) | Une recherche porte sur au moins tous les champs texte ; une action groupée sur 50 lignes s’applique ou renvoie la règle refusée ligne par ligne ; l’historique montre qui a changé quoi et quand ; navigation complète au clavier |
| 2 — Vues et navigation | Kanban par statut, smart buttons, sélecteur de vue et pagination dans `ControlPanel`, indicateurs cliquables | `ControlPanel`, nouveau `KanbanView`, `dashboard.tsx` | Un dépôt de carte lance la transition du workflow ou affiche son refus ; chaque indicateur ouvre la liste avec le même filtre |
| 3 — Analyse et confort | Calendrier, graphique groupé, filtres favoris, palette Ctrl+K, badge « Non installé » sur l’accueil | `CalendarView`, `GraphView`, `nav-links.tsx`, `app/page.tsx` | Le calendrier affiche les ressources qui ont un champ date ; un favori se rouvre à l’identique |

Chaque lot se termine par les tests du kit (`vertical_testing`), `tsc`, `eslint`, un audit WCAG AA des pages modifiées et une vérification dans le navigateur sur trois modules témoins : Archives historiques (136), Bibliothèque (71) et un module transport.

Question ouverte : faut-il commencer par le lot 1 seul, ou livrer les lots 1 et 2 ensemble ?
