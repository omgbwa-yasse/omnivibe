# Dictionnaire de données — Site web

Généré depuis `models.py`.


## Theme — theme

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| primary_color | CharField | non | #2563eb |  | primary colour  |
| secondary_color | CharField | non | #0f172a |  | secondary colour  |
| background_color | CharField | non | #ffffff |  | background  |
| text_color | CharField | non | #0f172a |  | text colour  |
| font | CharField | non | system-ui |  | font  |
| radius | PositiveSmallIntegerField | non | 8 |  | corner radius (px)  |
| custom_css | TextField | non |  |  | additional CSS  |

Contrainte `uniq_website_theme_code`.

## Site — site

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| slug | SlugField | non |  |  | public address — Public address: /s/<address>/ |
| domain | CharField | non |  |  | own domain — www.exemple.cm |
| tagline | CharField | non |  |  | tagline  |
| logo_url | CharField | non |  |  | logo  |
| favicon_url | CharField | non |  |  | favicon  |
| theme | ForeignKey | non |  | omni_website.Theme | theme  |
| primary_color | CharField | non |  |  | primary colour (overrides the theme)  |
| default_language | CharField | non | fr |  | default language  |
| languages | JSONField | non |  |  | languages — ["fr", "en"] |
| footer_text | CharField | non |  |  | footer text  |
| social | JSONField | non |  |  | social networks — {"facebook": "https://…", "whatsapp": "+237…"} |
| contact_email | CharField | non |  |  | contact email  |
| contact_phone | CharField | non |  |  | contact phone  |
| address | CharField | non |  |  | adresse  |
| seo_title | CharField | non |  |  | search-engine title  |
| seo_description | CharField | non |  |  | search-engine description  |
| maintenance_message | CharField | non | Le site est en cours de maintenance. Revenez bientôt. |  | maintenance message  |
| track_visits | BooleanField | non | True |  | count visits  |
| analytics_url | CharField | non |  |  | Matomo / Piwik address — https://stats.exemple.cm |
| analytics_site_id | CharField | non |  |  | Matomo site id  |
| home_page | ForeignKey | non |  | omni_website.Page | home page  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| published_at | DateTimeField | non |  |  | online since  |

Contrainte `uniq_website_site_code`.

## Page — page

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_website.Site | site  |
| parent | ForeignKey | non |  | omni_website.Page | parent page  |
| title | CharField | oui |  |  | titre  |
| slug | SlugField | non |  |  | adresse — Empty = home page |
| path | CharField | non |  |  | path  |
| language | CharField | non | fr |  | langue  |
| translation_of | ForeignKey | non |  | omni_website.Page | translation of  |
| template | CharField | non | default |  | layout  |
| blocks | JSONField | non |  |  | blocks (draft)  |
| live_blocks | JSONField | non |  |  | blocks (online)  |
| live_title | CharField | non |  |  | live title  |
| seo_title | CharField | non |  |  | search-engine title  |
| seo_description | CharField | non |  |  | search-engine description  |
| og_image | CharField | non |  |  | sharing image  |
| noindex | BooleanField | non | False |  | hide from search engines  |
| in_menu | BooleanField | non | True |  | show in the menu  |
| order | PositiveIntegerField | non | 0 |  | order  |
| publish_at | DateTimeField | non |  |  | publish at  |
| version | PositiveIntegerField | non | 0 |  | version  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| published_at | DateTimeField | non |  |  | published at  |

Contrainte `website_page_path`.

## PageRevision — page revision

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| page | ForeignKey | oui |  | omni_website.Page | page  |
| version | PositiveIntegerField | oui |  |  | version  |
| title | CharField | oui |  |  | titre  |
| blocks | JSONField | non |  |  | blocks  |
| note | CharField | non |  |  | change  |
| by_ai | BooleanField | non | False |  | made by the AI editor  |

Contrainte `website_revision_version`.

## MenuItem — menu item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_website.Site | site  |
| location | CharField | non | header |  | lieu  |
| label | CharField | oui |  |  | libellé  |
| page | ForeignKey | non |  | omni_website.Page | page  |
| url | CharField | non |  |  | or link  |
| parent | ForeignKey | non |  | omni_website.MenuItem | parent  |
| order | PositiveIntegerField | non | 0 |  | order  |
| new_tab | BooleanField | non | False |  | open in a new tab  |
| language | CharField | non |  |  | langue — Empty = every language |

## PostCategory — post category

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |

Contrainte `uniq_website_post_category_code`.

## Post — post

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_website.Site | site  |
| title | CharField | oui |  |  | titre  |
| slug | SlugField | oui |  |  | adresse  |
| excerpt | CharField | non |  |  | résumé  |
| cover_url | CharField | non |  |  | cover image  |
| blocks | JSONField | non |  |  | content (blocks)  |
| category | ForeignKey | non |  | omni_website.PostCategory | catégorie  |
| tags | JSONField | non |  |  | étiquettes  |
| author_name | CharField | non |  |  | author  |
| language | CharField | non | fr |  | langue  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| published_at | DateTimeField | non |  |  | published at  |

Contrainte `website_post_slug`.

## MediaAsset — media asset

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | non |  | omni_website.Site | site  |
| name | CharField | oui |  |  | nom  |
| url | CharField | oui |  |  | adresse  |
| alt | CharField | non |  |  | text alternative  |
| kind | CharField | non | image |  | type  |
| tags | JSONField | non |  |  | étiquettes  |

## Redirect — redirect

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_website.Site | site  |
| source | CharField | oui |  |  | old address — /ancienne-page |
| target | CharField | oui |  |  | new address  |
| permanent | BooleanField | non | True |  | permanent (301)  |
| hits | PositiveIntegerField | non | 0 |  | uses  |

Contrainte `website_redirect_source`.

## PageView — page view

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_website.Site | site  |
| path | CharField | oui |  |  | path  |
| day | DateField | oui |  |  | day  |
| views | PositiveIntegerField | non | 0 |  | views  |

Contrainte `website_view_day`.

## PostTag — post tag

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |

Contrainte `uniq_website_post_tag_code`.

## Component — component

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| site | ForeignKey | oui |  | omni_website.Site | site  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| description | CharField | non |  |  | description  |
| blocks | JSONField | non |  |  | content (blocks)  |

Contrainte `website_component_code`.
