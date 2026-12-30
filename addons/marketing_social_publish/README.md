# Réseaux sociaux (`marketing_social_publish`)

Add-on facultatif du module **24 Marketing**. Un contenu est écrit une fois, publié sur Facebook et Instagram tout de suite ou à une date, et ses commentaires se traitent dans Omni.

- **Requiert** : `marketing`, `communication_meta` (comptes connectés), `crm` (pistes).
- **Écrans** : `/marketing/social` (publications), `/marketing/social/new` (rédaction), `/marketing/social/comments` (commentaires). Le calendrier reste celui de Marketing, les comptes ceux de `/communication/meta`, les messages privés ceux de `/communication/inbox`.
- **Tâches** : `marketing_social_publish_due` (toutes les 10 minutes), `marketing_social_comments` (toutes les 15 minutes).
- **Paramètres** : tentatives avant échec (P01, 3), jours pendant lesquels les commentaires sont relus (P02, 30).
- **Droits** : `marketing_social_publish.view`, `.manage`, `.operate`. Rédiger demande aussi `marketing.add_contentitem`, publier `marketing.publish_contentitem`, créer une piste `crm.add_lead`.
- **Règles** : RG01 à RG07, en tête de `services.py`.
- **Démo** : `python manage.py seed_commercial_demo` ; « Simuler un commentaire » sur un compte de démonstration.
- **Tests** : `pytest addons/marketing_social_publish --nomigrations`.

## Mise en service avec un vrai compte

1. Dans l'application Meta, demander les autorisations : `pages_manage_posts`, `pages_read_engagement`, `pages_read_user_content`, `pages_manage_engagement`, `pages_manage_metadata`, `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`.
2. Connecter la page dans `/communication/meta` avec un jeton de page.
3. Abonner le webhook aux champs `feed` (page) et `comments` (Instagram). Sans webhook, les commentaires arrivent par la relecture toutes les 15 minutes.

## API

- `GET /api/v1/marketing_social_publish/board?entity=` et `/inbox?entity=&box=&network=&c=`
- `POST /api/v1/marketing_social_publish/compose` : `entity`, `body`, `hashtags`, `asset_url`, `title`, `targets` (`["<compte>:facebook"]`), `now`, `publish_on`, `publish_time`
- `POST /api/v1/marketing_social_publish/refresh`
- `POST …/publications/<id>/publish_now|cancel|simulate_comment`
- `POST …/comments/<id>/reply|hide|unhide|assign|close|reopen|create_lead`

## Limites

- Une image par publication, donnée par son adresse publique ; ni vidéo, ni carrousel, ni story.
- Facebook et Instagram seulement. L'API officielle de WhatsApp sert aux messages, pas aux statuts ni aux chaînes.
- Si le réseau accepte une publication mais que sa réponse se perd, la nouvelle tentative peut la publier deux fois.
