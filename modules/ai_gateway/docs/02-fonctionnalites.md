# 140 — Fonctionnalités et règles

## 1. Couverture automatique
| Façon dont le module expose son API | Ce que voit l'IA |
|---|---|
| Kit vertical (`VResource`) | Console 139 (champs, filtres, transitions) |
| `omni.resource.Resource`, modules sectoriels | Collection : champs, champs modifiables, filtres ; actions `…/<pk>/<action>` |
| ViewSet DRF | Collection ; champs lus et écrits d'après les sérialiseurs (`@extend_schema`, `X(data=…)`) ; chaque `@action` avec ses paramètres |
| Vue DRF ou fonction organisée en collection (`E`, `E/<pk>`, `E/<pk>/<étape>`) | Collection ; champs lus dans le code (`d.get("x")`, listes `FIELDS`) ; étapes possibles (`step in (…)`) |
| Autre route | `call METHOD chemin` (listée par `help <module>`) |

L'adresse d'une ressource est toujours `module/…` : par exemple `tasks/tasks`, `archives/documents`, `calendar/events`. Les identifiants peuvent être des nombres ou des UUID.

## 2. Règles de gestion
| Règle | Contenu |
|---|---|
| RG01 | Chaque appel passe par la vraie vue du module, au nom de l'utilisateur connecté. L'IA ne peut rien faire que la personne ne puisse faire à l'écran. |
| RG02 | Un module n'est montré à l'IA que s'il est activé pour l'entité et que la personne y détient au moins un droit. Les politiques de la console 139 (interdit, lecture, écriture) s'appliquent à tous les modules. Les modules 8, 139 et 140 ne sont jamais atteignables. |
| RG03 | Les champs envoyés en écriture doivent être ceux que le module accepte, s'il les déclare ; sinon le module décide. Les champs sensibles (P10 du 139) sont refusés. |
| RG04 | Chaque écriture est soumise à la personne. Dans le panneau, c'est la carte « Action à confirmer » ; dans la console, l'aperçu. L'aperçu exécute la vue dans une transaction annulée, sauf pour les actions qui ont des effets hors de la base (P04 : envoi, synchronisation, export, téléchargement, paiement…), qui sont décrites sans être lancées. |
| RG05 | Les réponses sont normalisées : `{data,total}` pour les listes, l'objet pour une fiche, un message pour un fichier. |
| RG06 | Historique compact : seuls les P02 derniers résultats d'outil restent entiers ; les plus anciens sont réduits à P03 caractères. |
| RG07 | Quelques lignes de règles sont ajoutées au message système (P05) : grammaire, commandes groupées, citer `@module/ressource/id`, ne jamais inventer un identifiant, page courante `[page: …]`. |
| RG08 | Le panneau transforme `@module/ressource/id` en lien « Ouvrir ↗ » vers la fiche (table `lib/ai-links.ts`), ou à défaut vers l'accueil du module. |

## 3. Panneau latéral
- Le bouton ✦ se trouve dans la barre du haut, après le nom de l'utilisateur. Il n'apparaît que si l'assistant (module 8) est activé.
- Le panneau s'ouvre à droite et occupe 420 px ; sur mobile, il prend tout l'écran. Il reste ouvert quand on change de page et garde la conversation.
- La page affichée est transmise à l'IA. On peut donc dire « classe ce document » sur une fiche d'archivage.
- Entrée envoie le message, Maj+Entrée va à la ligne. Le bouton ＋ ouvre une nouvelle conversation.
