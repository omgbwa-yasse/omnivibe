# API REST — module website

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/website/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Sites | `website/sites` | code, entity_id, home_page_id, id, name, published_at, status, theme_id | go_online, go_offline | starter, preview_link, set_theme, blocks, stats |
| Pages | `website/pages` | entity_id, id, language, parent_id, path, publish_at, published_at, site_id, status, title, translation_of_id, updated_at | publish, schedule, unpublish | add_block, update_block, move_block, remove_block, duplicate_block, set_blocks, undo, restore, outline, duplicate, translate |
| Révisions | `website/revisions` | created_at, created_by_id, entity_id, id, page_id, title | — | — |
| Menus | `website/menu` | entity_id, id, label, location, page_id, parent_id, site_id | — | — |
| Médiathèque | `website/media` | entity_id, id, kind, name, site_id | — | — |
| Articles | `website/posts` | category_id, entity_id, id, published_at, site_id, status, title | publish, unpublish | — |
| Catégories d'articles | `website/post-categories` | code, entity_id, id, name | — | — |
| Thèmes | `website/themes` | code, entity_id, id, name | — | — |
| Redirections | `website/redirects` | entity_id, id, site_id | — | — |
| Composants réutilisables | `website/components` | code, description, entity_id, id, name, site_id | — | — |
| Étiquettes d'articles | `website/post-tags` | code, entity_id, id, name | — | — |
| Visites | `website/views` | day, entity_id, id, path, site_id | — | — |

## Événements émis

- `website.page.edited`
- `website.page.published`
- `website.page.unpublished`
- `website.post.published`
- `website.site.offline`
- `website.site.online`
