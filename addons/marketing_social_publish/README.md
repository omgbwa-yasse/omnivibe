# Réseaux sociaux (`marketing_social_publish`)

Add-on facultatif du module **24 Marketing**. Un contenu est écrit une fois, publié sur Facebook, Instagram et LinkedIn tout de suite ou à une date, et ses commentaires se traitent dans Omni.

- **Requiert** : `marketing`, `communication_meta` (comptes connectés), `crm` (pistes).
- **Écrans** : `/marketing/social` (publications), `/marketing/social/new` (rédaction), `/marketing/social/comments` (commentaires), `/marketing/social/accounts` (comptes connectés). Le calendrier reste celui de Marketing, les messages privés ceux de `/communication/inbox`.
- **Tâches** : `marketing_social_publish_due` (toutes les 10 minutes), `marketing_social_comments` (toutes les 15 minutes).
- **Paramètres** : tentatives avant échec (P01, 3), jours pendant lesquels les commentaires sont relus (P02, 30).
- **Droits** : `marketing_social_publish.view`, `.manage`, `.operate`. Rédiger demande aussi `marketing.add_contentitem`, publier `marketing.publish_contentitem`, créer une piste `crm.add_lead`.
- **Connecter un compte** : `marketing_social_publish.manage`, et `communication.admin` pour Facebook et Instagram.
- **Règles** : RG01 à RG07 en tête de `services.py`, RG08 et RG09 en tête de `connect.py`.
- **Démo** : `python manage.py seed_commercial_demo` ; « Simuler un commentaire » sur un compte de démonstration.
- **Tests** : `pytest addons/marketing_social_publish --nomigrations`.

## Mise en service de la connexion en un clic

À faire une seule fois pour le serveur. Ensuite, chaque entité connecte ses pages depuis `/marketing/social/accounts`.

Adresse de retour à déclarer chez Meta et chez LinkedIn : `<OMNI_PUBLIC_WEB_URL>/marketing/social/accounts/callback` (https).

**Facebook et Instagram** — application créée sur developers.facebook.com :

1. Variables : `OMNI_META_APP_ID`, `OMNI_META_APP_SECRET`, `OMNI_META_VERIFY_TOKEN` (un texte secret de votre choix). Avec « Facebook Login for Business », ajouter `OMNI_META_LOGIN_CONFIG_ID`.
2. Autorisations à faire valider par Meta : `pages_show_list`, `pages_read_engagement`, `pages_read_user_content`, `pages_manage_posts`, `pages_manage_engagement`, `pages_manage_metadata`, `pages_messaging`, `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`, `instagram_manage_messages`.
3. Webhook de l'application : `<adresse publique de l'API>/api/v1/communication_meta/webhook`, avec le jeton `OMNI_META_VERIFY_TOKEN` ; champs `feed` et `messages` (Page), `comments` et `messages` (Instagram).

**LinkedIn** — application créée sur developer.linkedin.com, avec le produit « Community Management API » (LinkedIn étudie la demande) :

1. Variables : `OMNI_LINKEDIN_CLIENT_ID`, `OMNI_LINKEDIN_CLIENT_SECRET`.
2. L'autorisation dure 60 jours. Omni prévient une semaine avant la fin ; il la renouvelle seul si LinkedIn accorde un jeton de renouvellement.
3. LinkedIn retire chaque version de son API au bout d'un an environ : `OMNI_LINKEDIN_VERSION` (202611 par défaut) la change sans nouvelle version d'Omni. `OMNI_META_GRAPH_VERSION` fait de même pour Meta (v25.0).

## Connexion à la main d'une page Meta

1. Dans l'application Meta, demander les autorisations : `pages_manage_posts`, `pages_read_engagement`, `pages_read_user_content`, `pages_manage_engagement`, `pages_manage_metadata`, `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`.
2. Connecter la page dans `/communication/meta` avec un jeton de page.
3. Abonner le webhook aux champs `feed` (page) et `comments` (Instagram). Sans webhook, les commentaires arrivent par la relecture toutes les 15 minutes.

## API

- `GET /api/v1/marketing_social_publish/board?entity=` et `/inbox?entity=&box=&network=&c=`
- `POST /api/v1/marketing_social_publish/compose` : `entity`, `body`, `hashtags`, `asset_url`, `title`, `targets` (`["<compte>:facebook"]`), `now`, `publish_on`, `publish_time`
- `POST /api/v1/marketing_social_publish/refresh`
- `GET …/accounts?entity=` ; `POST …/accounts/start|demo|disconnect|finish`
- `POST …/publications/<id>/publish_now|cancel|simulate_comment`
- `POST …/comments/<id>/reply|hide|unhide|assign|close|reopen|create_lead`

## Limites

- LinkedIn : pages d'entreprise seulement, pas les profils personnels ; un commentaire ne peut pas être masqué et le nom de son auteur n'est pas toujours donné.
- Écrit d'après la documentation publique de Meta et de LinkedIn ; pas encore essayé avec de vrais comptes.
- Une image par publication, donnée par son adresse publique ; ni vidéo, ni carrousel, ni story.
- L'API officielle de WhatsApp sert aux messages, pas aux statuts ni aux chaînes.
- Si le réseau accepte une publication mais que sa réponse se perd, la nouvelle tentative peut la publier deux fois.
